"""Padrón y vista previa privada sobre inscripciones de la publicación."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import error
from apps.organizations.models import Grant
from apps.organizations.views import active
from apps.registrations.models import Entry
from apps.registrations.payments import balances, sporting_clear

from .group_draw import DRAW_VERSION, draw_groups, round_robin, validate_groups
from .models import Competition, CompetitiveMatch, Tournament
from .rules import current_rules
from .set_scores import match_winner
from .views import effective_state, organizations


class PreviewInput(serializers.Serializer):
    minimum = serializers.IntegerField(min_value=1)
    preferred = serializers.ChoiceField(choices=[3, 4])
    qualifying = serializers.IntegerField(min_value=1)
    seed = serializers.IntegerField(min_value=0, max_value=2**31 - 1)
    seeded = serializers.ListField(
        child=serializers.IntegerField(min_value=1), default=list
    )
    groups = serializers.ListField(
        child=serializers.ListField(child=serializers.IntegerField()), required=False
    )


def roster(competition):
    entries = (
        Entry.objects.filter(
            competition=competition.pk,
            publication__tournament=competition.tournament,
            state="CONFIRMED",
        )
        .order_by("pk")
        .prefetch_related("participants__player")
    )
    pairs = []
    issues = []
    seen = set()
    for entry in entries:
        members = list(entry.participants.all())
        players = {member.player_id for member in members}
        if (
            len(players) != 2
            or None in players
            or seen & players
            or not sporting_clear(entry)
            or balances(entry)["pending"]
        ):
            issues.append(entry.pk)
            continue
        seen.update(players)
        from .replacements import current_player

        actual = [current_player(member) for member in members]
        pairs.append(
            {
                "id": entry.pk,
                "members": [f"{p.first_name} {p.last_name}" for p in actual],
                "member_ids": [m.pk for m in members],
            }
        )
    return pairs, issues


class GroupPreview(APIView):
    def competition(self, request, pk):
        if not active(request.user).filter(kind=Grant.Kind.ORGANIZER).exists():
            raise PermissionDenied
        return get_object_or_404(
            Competition.objects.select_related("tournament"),
            pk=pk,
            tournament__scope__organization__in=organizations(request.user),
        )

    def get(self, request, pk):
        competition = self.competition(request, pk)
        pairs, issues = roster(competition)
        current = competition.draws.order_by("-version").first()
        return Response(
            {
                "pairs": pairs,
                "inconsistent_entries": issues,
                "version": current.version if current else 0,
                "structure": current.structure if current else None,
                "published": competition.draws.filter(published=True).exists(),
                "courts": list(
                    competition.tournament.published_windows.order_by("court_id")
                    .values("court_id", "court__name")
                    .distinct()
                ),
                "matches": list(
                    CompetitiveMatch.objects.filter(draw__competition=competition)
                    .order_by("number")
                    .values("number", "state", "version", "left_id", "right_id", "round")
                ),
                "formats": list(
                    current_rules()
                    .filter(rule__kind="format", active=True)
                    .values("id", "label")
                ),
            }
        )

    def post(self, request, pk):
        competition = self.competition(request, pk)
        if effective_state(competition.tournament) not in ("REGISTRATION_CLOSED", "IN_PROGRESS"):
            raise serializers.ValidationError(
                "Cerrá las inscripciones antes del sorteo."
            )
        data = PreviewInput(data=request.data)
        data.is_valid(raise_exception=True)
        settings = data.validated_data
        pairs, issues = roster(competition)
        if issues or len(pairs) < settings["minimum"]:
            raise serializers.ValidationError(
                "Revisá el padrón y el mínimo de parejas."
            )
        entries = [pair["id"] for pair in pairs]
        try:
            drawn = draw_groups(
                entries, settings["preferred"], settings["seed"], settings["seeded"]
            )
            groups = settings.get("groups", drawn)
            validate_groups(entries, groups)
            if sorted(map(len, groups)) != sorted(map(len, drawn)):
                raise ValueError(
                    "La edición debe conservar los tamaños de la distribución."
                )
            if settings["qualifying"] > min(map(len, groups)):
                raise ValueError("Hay más clasificados que parejas en un grupo.")
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return Response(
            {
                "algorithm_version": DRAW_VERSION,
                "seed": settings["seed"],
                "groups": [
                    {"number": index, "entries": group, "matches": round_robin(group)}
                    for index, group in enumerate(groups, start=1)
                ],
            }
        )


class SaveDraw(PreviewInput):
    knockout_format = serializers.IntegerField(min_value=1, required=False)
    key = serializers.UUIDField()
    expected_version = serializers.IntegerField(min_value=0)
    publish = serializers.BooleanField()
    format_revision = serializers.IntegerField(min_value=1)


class GroupStructure(GroupPreview):
    def get(self, request, pk):
        draw = self.competition(request, pk).draws.order_by("-version").first()
        return Response(
            {
                "version": draw.version if draw else 0,
                "published": bool(draw and draw.published),
                "structure": draw.structure if draw else None,
            }
        )

    @transaction.atomic
    def post(self, request, pk):
        competition = self.competition(request, pk)
        Tournament.objects.select_for_update().get(pk=competition.tournament_id)
        Competition.objects.select_for_update().get(pk=competition.pk)
        data = SaveDraw(data=request.data)
        data.is_valid(raise_exception=True)
        settings = data.validated_data
        previous = competition.draws.filter(key=settings["key"]).first()
        if previous:
            return Response(
                {"version": previous.version, "published": previous.published}
            )
        current = competition.draws.order_by("-version").first()
        version = current.version if current else 0
        if (
            competition.draws.filter(published=True).exists()
            or version != settings["expected_version"]
        ):
            return error(409, "draw_locked", "La estructura cambió o ya fue publicada.")
        preview = super().post(request, pk).data
        rule = get_object_or_404(
            current_rules(),
            pk=settings["format_revision"],
            rule__kind="format",
            active=True,
        )
        knockout = get_object_or_404(current_rules(), pk=settings.get("knockout_format", rule.pk),
                                     rule__kind="format", active=True)
        try:
            match_winner([], rule.parameters)
            match_winner([], knockout.parameters)
        except (KeyError, ValueError) as exc:
            raise serializers.ValidationError(
                "El formato seleccionado es incompatible."
            ) from exc
        structure = {
            **preview,
            "format_revision": rule.pk,
            "parameters": rule.parameters,
            "knockout_format": knockout.pk,
            "knockout_parameters": knockout.parameters,
            **{
                k: settings[k] for k in ("minimum", "preferred", "qualifying", "seeded")
            },
        }
        draw = competition.draws.create(
            actor=request.user,
            key=settings["key"],
            version=version + 1,
            published=settings["publish"],
            structure=structure,
        )
        if draw.published:
            number = 0
            for group in structure["groups"]:
                for left, right in group["matches"]:
                    number += 1
                    CompetitiveMatch.objects.create(
                        draw=draw,
                        group=group["number"],
                        number=number,
                        left_id=left,
                        right_id=right,
                        format=rule,
                        state="READY",
                    )
        return Response(
            {"version": draw.version, "published": draw.published}, status=201
        )
