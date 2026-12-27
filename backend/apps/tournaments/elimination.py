from dataclasses import asdict
from random import Random

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response

from apps.common.views import error

from .bracket import knockout_rounds
from .models import Competition, CompetitiveMatch, Tournament
from .preparation import GroupPreview, roster
from .rules import current_rules
from .set_scores import match_winner
from .standings import Outcome, standings
from .views import effective_state


def group_table(draw, group):
    matches = list(
        draw.matches.filter(group=group["number"]).prefetch_related("revisions")
    )
    outcomes = []
    for match in matches:
        latest = max(match.revisions.all(), key=lambda row: row.version, default=None)
        if latest and "outcome" in latest.score:
            outcomes.append(Outcome(**latest.score["outcome"]))
    rows = standings(group["entries"], outcomes)
    basis = [m.version for m in sorted(matches, key=lambda m: m.number)]
    decision = (
        draw.decisions.filter(group=group["number"], basis=basis)
        .order_by("-pk")
        .first()
    )
    if decision:
        unresolved = {r.entry: r for r in rows if r.position is None}
        ordered = iter(decision.entries)
        for index, row in enumerate(rows):
            if row.entry in unresolved:
                rows[index] = unresolved[next(ordered)]
                rows[index].position = index + 1
    return rows, bool(matches) and len(outcomes) == len(matches)


class BracketInput(serializers.Serializer):
    key = serializers.UUIDField()
    publish = serializers.BooleanField()
    seed = serializers.IntegerField(min_value=0)
    minimum = serializers.IntegerField(min_value=1)
    format_revision = serializers.IntegerField(min_value=1)
    positions = serializers.ListField(
        child=serializers.IntegerField(min_value=1, allow_null=True), required=False
    )
    seeded = serializers.ListField(
        child=serializers.IntegerField(min_value=1), default=list
    )
    bye_entries = serializers.ListField(
        child=serializers.IntegerField(min_value=1), default=list
    )
    expected_version = serializers.IntegerField(min_value=0)


class Elimination(GroupPreview):
    @transaction.atomic
    def post(self, request, pk):
        comp = self.competition(request, pk)
        Tournament.objects.select_for_update().get(pk=comp.tournament_id)
        Competition.objects.select_for_update().get(pk=pk)
        form = BracketInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        previous = comp.draws.filter(key=data["key"]).first()
        if previous:
            return Response(previous.structure)
        current = comp.draws.order_by("-version").first()
        published = comp.draws.filter(published=True).first()
        if (current.version if current else 0) != data["expected_version"]:
            return error(409, "stale_draw", "Revisá la última versión del cuadro.")
        if effective_state(comp.tournament) not in ("REGISTRATION_CLOSED", "IN_PROGRESS"):
            raise serializers.ValidationError("Se requieren inscripciones cerradas.")
        if published and published.matches.filter(round__isnull=False).exists():
            return error(409, "bracket_locked", "El cuadro ya fue publicado.")
        origins = {}
        if published:
            entries = []
            for group in published.structure["groups"]:
                rows, complete = group_table(published, group)
                if not complete or any(row.position is None for row in rows):
                    raise serializers.ValidationError(
                        "Resolvé los resultados y desempates del grupo."
                    )
                for row in rows[: published.structure["qualifying"]]:
                    entries.append(row.entry)
                    origins[row.entry] = {
                        "group": group["number"],
                        "position": row.position,
                    }
        else:
            pairs, issues = roster(comp)
            if issues:
                raise serializers.ValidationError(
                    "Revisá las inconsistencias del padrón."
                )
            entries = [pair["id"] for pair in pairs]
        if len(entries) < max(2, data["minimum"]):
            raise serializers.ValidationError("Faltan parejas para generar el cuadro.")
        if len(set(data["seeded"])) != len(data["seeded"]) or not set(
            data["seeded"]
        ) <= set(entries):
            raise serializers.ValidationError(
                "Revisá los cabezas de serie de la llave."
            )
        positions = data.get("positions")
        if positions is None:
            byes = data["bye_entries"]
            capacity = 1 << (len(entries) - 1).bit_length()
            if (
                len(set(byes)) != capacity - len(entries)
                or len(set(byes)) != len(byes)
                or not set(byes) <= set(entries)
            ):
                raise serializers.ValidationError(
                    {"bye_entries": f"Asigná {capacity - len(entries)} pases libres."}
                )
            remaining = sorted(set(entries) - set(byes))
            rng = Random(data["seed"])
            rng.shuffle(remaining)
            duels = list(zip(remaining[::2], remaining[1::2], strict=True)) + [
                (entry, None) for entry in byes
            ]
            rng.shuffle(duels)
            positions = [entry for duel in duels for entry in duel]
        if sorted(entry for entry in positions if entry is not None) != sorted(entries):
            raise serializers.ValidationError(
                "El cuadro debe incluir exactamente las parejas habilitadas."
            )
        if published:
            frozen = published.structure.get("knockout_format", comp.format_id)
            if data["format_revision"] != frozen:
                raise serializers.ValidationError("El formato eliminatorio ya está congelado.")
            from .models import RuleRevision

            rule = RuleRevision.objects.get(pk=frozen)
        else:
            rule = get_object_or_404(current_rules(), pk=data["format_revision"], rule__kind="format", active=True)
        try:
            match_winner([], rule.parameters)
            rounds = knockout_rounds(positions)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        structure = {
            "mode": "knockout",
            "positions": positions,
            "origins": origins,
            "seeded": data["seeded"],
            "seed": data["seed"],
            "minimum": data["minimum"],
            "format_revision": rule.pk,
            "parameters": rule.parameters,
            "rounds": [[asdict(tie) for tie in stage] for stage in rounds],
        }
        revision = comp.draws.create(
            key=data["key"],
            version=data["expected_version"] + 1,
            actor=request.user,
            published=data["publish"] and not published,
            structure=structure,
        )
        if data["publish"]:
            draw = published or revision
            offset = draw.matches.count()
            sources = {}
            for stage, ties in enumerate(rounds, 1):
                for tie in ties:
                    slots = {}
                    for name, slot in (("left", tie.left), ("right", tie.right)):
                        if slot.origin == "entry":
                            slots[name + "_id"] = slot.identifier
                        else:
                            slots[name + "_source"] = sources[slot.identifier]
                    ready = "left_id" in slots and "right_id" in slots
                    sources[tie.identifier] = CompetitiveMatch.objects.create(
                        draw=draw,
                        round=stage,
                        number=offset + tie.identifier,
                        format=rule,
                        state="READY" if ready else "WAITING_PARTICIPANTS",
                        **slots,
                    )
        return Response(structure, status=201)


class ResolveGroup(GroupPreview):
    @transaction.atomic
    def post(self, request, pk, number):
        comp = self.competition(request, pk)
        Competition.objects.select_for_update().get(pk=pk)
        draw = get_object_or_404(comp.draws, published=True)
        group = next(
            (g for g in draw.structure.get("groups", []) if g["number"] == number), None
        )
        if not group or draw.matches.filter(round__isnull=False).exists():
            raise serializers.ValidationError(
                "El grupo no está disponible para desempatar."
            )
        reason = serializers.CharField(max_length=500).run_validation(
            request.data.get("reason")
        )
        order = serializers.ListField(child=serializers.IntegerField()).run_validation(
            request.data.get("entries")
        )
        rows, complete = group_table(draw, group)
        tied = [r for r in rows if r.position is None]
        if not complete or not tied or sorted(order) != sorted(r.entry for r in tied):
            raise serializers.ValidationError(
                "Ordená únicamente las parejas que siguen empatadas."
            )
        by_entry = {r.entry: (r.won, r.difference) for r in tied}
        if [by_entry[i] for i in order] != [by_entry[r.entry] for r in tied]:
            raise serializers.ValidationError("Respetá las diferencias ya resueltas.")
        basis = list(
            draw.matches.filter(group=number)
            .order_by("number")
            .values_list("version", flat=True)
        )
        draw.decisions.create(
            group=number, basis=basis, entries=order, actor=request.user, reason=reason
        )
        return Response({"entries": order})


class Finish(GroupPreview):
    @transaction.atomic
    def post(self, request, pk):
        from .models import CompetitionFinish, CorrectionCase

        comp = self.competition(request, pk)
        tournament = Tournament.objects.select_for_update().get(pk=comp.tournament_id)
        Competition.objects.select_for_update().get(pk=pk)
        previous = CompetitionFinish.objects.filter(competition=comp).first()
        if previous:
            return Response(
                {"champion": previous.champion_id, "runner_up": previous.runner_up_id}
            )
        draw = get_object_or_404(comp.draws, published=True)
        if CorrectionCase.objects.filter(
            match__draw=draw, decision__isnull=True
        ).exists():
            raise serializers.ValidationError(
                "Hay expedientes de corrección pendientes."
            )
        final = (
            draw.matches.filter(round__isnull=False)
            .order_by("-round", "-number")
            .first()
        )
        if (
            not final
            or not final.winner_id
            or draw.matches.exclude(
                state__in=["FINISHED", "RETIRED", "WALKOVER"]
            ).exists()
        ):
            raise serializers.ValidationError(
                "Quedan partidos o resoluciones obligatorias pendientes."
            )
        runner = final.right_id if final.winner_id == final.left_id else final.left_id
        CompetitionFinish.objects.create(
            competition=comp,
            champion_id=final.winner_id,
            runner_up_id=runner,
            actor=request.user,
        )
        if not tournament.competitions.filter(finish__isnull=True).exists():
            tournament.state = "FINISHED"
            tournament.version += 1
            tournament.save(update_fields=["state", "version"])
        return Response({"champion": final.winner_id, "runner_up": runner})
