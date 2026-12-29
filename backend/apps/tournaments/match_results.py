"""Comandos de marcador, serializados por competencia y versión."""

from dataclasses import asdict

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import error
from apps.registrations.models import Participant

from .models import Competition, CompetitiveMatch, CorrectionCase, MatchParticipant
from .preparation import GroupPreview
from .replacements import current_player
from .set_scores import match_winner, validate_tiebreaks
from .standings import played_outcome, walkover


class ResultInput(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=[
            "start",
            "sets",
            "finish",
            "suspend",
            "resume",
            "restart",
            "cancel",
            "walkover",
            "retire",
            "correct",
        ]
    )
    key = serializers.UUIDField()
    expected_version = serializers.IntegerField(min_value=0)
    sets = serializers.ListField(
        child=serializers.ListField(
            child=serializers.IntegerField(min_value=0), min_length=2, max_length=2
        ),
        max_length=3,
        required=False,
    )
    side = serializers.ChoiceField(choices=[0, 1], required=False)
    reason = serializers.CharField(max_length=500, required=False)
    award = serializers.ChoiceField(choices=["sets_only", "six_zero"], required=False)
    unfinished = serializers.ListField(
        child=serializers.IntegerField(min_value=0),
        min_length=2,
        max_length=2,
        required=False,
    )
    tiebreaks = serializers.DictField(
        child=serializers.ListField(
            child=serializers.IntegerField(min_value=0), min_length=2, max_length=2
        ),
        required=False,
    )
    court = serializers.IntegerField(min_value=1, required=False)


TRANSITIONS = {
    "start": ({"READY"}, "IN_PROGRESS"),
    "sets": ({"IN_PROGRESS"}, "IN_PROGRESS"),
    "finish": ({"IN_PROGRESS"}, "FINISHED"),
    "suspend": ({"IN_PROGRESS"}, "SUSPENDED"),
    "resume": ({"SUSPENDED"}, "IN_PROGRESS"),
    "restart": ({"SUSPENDED"}, "IN_PROGRESS"),
    "cancel": ({"READY", "SUSPENDED"}, "CANCELLED"),
    "walkover": ({"READY"}, "WALKOVER"),
    "retire": ({"IN_PROGRESS"}, "RETIRED"),
    "correct": ({"FINISHED"}, "FINISHED"),
}


def capture_participants(match):
    snapshots = []
    for side, entry in enumerate((match.left, match.right)):
        members = list(Participant.objects.filter(entry=entry))
        if (
            entry.state != "CONFIRMED"
            or len(members) != 2
            or any(not m.player_id or not m.consented_at for m in members)
        ):
            raise ValueError("Revisá los integrantes confirmados antes de empezar.")
        snapshots.extend(
            MatchParticipant(match=match, side=side, member=m, player=current_player(m))
            for m in members
        )
    if len({s.player_id for s in snapshots}) != 4:
        raise ValueError("Los participantes deben ser cuatro jugadores distintos.")
    MatchParticipant.objects.bulk_create(snapshots)


def score_command(match, data, previous):
    action = data["action"]
    score = previous.score.copy() if previous else {"sets": []}
    score["action"] = action
    params = match.format.parameters
    sides = [match.left_id, match.right_id]
    if action == "restart":
        score = {"sets": [], "action": action}
    if action in ("sets", "finish", "correct", "retire"):
        sets = data.get("sets", score["sets"])
        if action != "correct" and sets[: len(score["sets"])] != score["sets"]:
            raise ValueError("Conservá los sets registrados o solicitá una corrección.")
        match_winner(sets, params)
        score["sets"] = sets
        details = data.get(
            "tiebreaks", {} if action == "correct" else score.get("tiebreaks", {})
        )
        validate_tiebreaks(sets, details, params)
        score["tiebreaks"] = details
    if action in ("finish", "correct"):
        score["outcome"] = asdict(played_outcome(sides, score["sets"], params))
    if action in ("retire", "walkover"):
        if "side" not in data:
            raise ValueError("Identificá la pareja ausente o lesionada.")
        losing = data["side"]
        if action == "walkover":
            score["award"] = data.get("award")
            result = walkover(sides[1 - losing], sides[losing], score["award"])
        else:
            score["unfinished"] = data.get("unfinished")
            result = played_outcome(
                sides,
                score["sets"],
                params,
                retired=losing,
                unfinished=score["unfinished"],
            )
        score["outcome"] = asdict(result)
    return score


class MatchCommand(APIView):
    @transaction.atomic
    def post(self, request, pk, number):
        competition = GroupPreview().competition(request, pk)
        from .models import Tournament

        tournament = Tournament.objects.select_for_update().get(pk=competition.tournament_id)
        Competition.objects.select_for_update().get(pk=competition.pk)
        match = get_object_or_404(
            CompetitiveMatch.objects.select_for_update(),
            draw__competition=competition,
            draw__published=True,
            number=number,
        )
        data = ResultInput(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        duplicate = match.revisions.filter(key=values["key"]).first()
        if duplicate:
            return Response({"version": duplicate.version, "state": duplicate.state})
        if hasattr(competition, "finish"):
            return error(
                409, "competition_finished", "La competencia está consolidada."
            )
        action = values["action"]
        allowed, target = TRANSITIONS[action]
        if match.version != values["expected_version"] or match.state not in allowed:
            return error(
                409, "stale_match", "Recargá el partido y revisá su estado y versión."
            )
        if action in (
            "correct",
            "retire",
            "cancel",
            "restart",
            "suspend",
            "walkover",
        ) and not values.get("reason"):
            raise serializers.ValidationError(
                {"reason": "Indicá el motivo de la resolución."}
            )

        now = timezone.now()
        try:
            score = score_command(
                match, values, match.revisions.order_by("-version").first()
            )
            if action == "start":
                court = values.get("court")
                if not competition.tournament.published_windows.filter(
                    court_id=court
                ).exists():
                    raise ValueError("Elegí una cancha publicada del torneo.")
                capture_participants(match)
                match.started_at = now
                match.court_id = court
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        if "outcome" in score:
            winner = score["outcome"]["winner"]

            def open_case():
                case, _ = CorrectionCase.objects.get_or_create(
                    match=match,
                    key=values["key"],
                    defaults={
                        "version": match.version,
                        "proposed": score,
                        "reason": values["reason"],
                        "actor": request.user,
                    },
                )
                return error(
                    409,
                    "admin_review",
                    f"Se abrió el expediente {case.pk}. Se conserva el resultado vigente.",
                )

            if (
                action == "correct"
                and match.group
                and (not hasattr(match.draw, "slot_plan") or match.draw.slot_plan.resolved)
                and match.draw.matches.filter(round__isnull=False).exists()
            ):
                from .elimination import group_table
                from .standings import Outcome, standings

                group = next(
                    g
                    for g in match.draw.structure["groups"]
                    if g["number"] == match.group
                )
                before, _ = group_table(match.draw, group)
                all_scores = [Outcome(**score["outcome"])]
                for other in match.draw.matches.filter(group=match.group).exclude(
                    pk=match.pk
                ):
                    last = other.revisions.order_by("-version").first()
                    if last and "outcome" in last.score:
                        all_scores.append(Outcome(**last.score["outcome"]))
                after = standings(group["entries"], all_scores)
                count = match.draw.structure["qualifying"]
                if any(r.position is None for r in after[:count]):
                    return open_case()
                changes = {
                    a.entry: b.entry
                    for a, b in zip(before[:count], after[:count], strict=True)
                    if a.entry != b.entry
                }
                affected = []
                for child in match.draw.matches.filter(round__isnull=False):
                    fields = []
                    for field in ("left", "right"):
                        entry = getattr(child, field + "_id")
                        if entry in changes and not getattr(
                            child, field + "_source_id"
                        ):
                            if child.state not in ("READY", "WAITING_PARTICIPANTS"):
                                return open_case()
                            setattr(child, field + "_id", changes[entry])
                            fields.append(field)
                    if fields:
                        affected.append((child, fields))
                for child, fields in affected:
                    child.version += 1
                    child.save(update_fields=[*fields, "version"])
            for field in ("left", "right"):
                descendants = CompetitiveMatch.objects.filter(
                    **{field + "_source": match}
                )
                if (
                    match.winner_id != winner
                    and descendants.exclude(
                        state__in=["WAITING_PARTICIPANTS", "READY"]
                    ).exists()
                ):
                    return open_case()
            for field in ("left", "right"):
                for child in CompetitiveMatch.objects.filter(
                    **{field + "_source": match}
                ):
                    if getattr(child, field + "_id") == winner:
                        continue
                    setattr(child, field + "_id", winner)
                    child.version += 1
                    if (
                        child.left_id
                        and child.right_id
                        and child.state == "WAITING_PARTICIPANTS"
                    ):
                        child.state = "READY"
                    child.save(update_fields=[field, "state", "version"])
                    from .schedule_notices import announce_match

                    announce_match(child, "participants")
            match.winner_id = winner
        match.version += 1
        match.state = target
        if action in ("finish", "retire", "walkover", "cancel"):
            match.ended_at = now
        match.save()
        if action in ("start","walkover") and tournament.state in ("REGISTRATION_CLOSED","REGISTRATION_OPEN"):
            tournament.state = "IN_PROGRESS"
            tournament.version += 1
            tournament.save(update_fields=["state","version"])
        match.revisions.create(
            key=values["key"],
            version=match.version,
            state=target,
            score=score,
            actor=request.user,
            reason=values.get("reason", ""),
        )
        if action in ("suspend", "resume"):
            from .schedule_notices import announce_match

            announce_match(match, action)
        return Response({"version": match.version, "state": target})


class CorrectionQueue(APIView):
    def get(self, request):
        from apps.organizations.views import require_admin

        require_admin(request.user)
        return Response(
            list(
                CorrectionCase.objects.order_by("pk").values(
                    "id",
                    "match_id",
                    "version",
                    "proposed",
                    "reason",
                    "created_at",
                    "actor_id",
                    "decision__reason",
                )
            )
        )


class UpholdResult(APIView):
    @transaction.atomic
    def post(self, request, pk):
        from apps.organizations.views import require_admin

        from .models import CorrectionDecision

        require_admin(request.user)
        case = get_object_or_404(CorrectionCase.objects.select_for_update(), pk=pk)
        reason = serializers.CharField(max_length=500).run_validation(
            request.data.get("reason")
        )
        decision, _ = CorrectionDecision.objects.get_or_create(
            case=case, defaults={"actor": request.user, "reason": reason}
        )
        return Response({"id": decision.pk, "reason": decision.reason})
