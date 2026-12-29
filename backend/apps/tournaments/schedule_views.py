from itertools import combinations

from django.db import OperationalError, connection, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import error
from apps.registrations.invitations import active_role

from .models import Tournament
from .schedule_generation import generate
from .schedule_input import ScheduleInput, instant, minute
from .scheduling import resource_conflicts
from .views import organizations


class Span(serializers.Serializer):
    start = serializers.CharField()
    end = serializers.CharField()

    def validate(self, attrs):
        try:
            if minute(attrs["start"]) < minute(attrs["end"]):
                return attrs
        except (ValueError, OverflowError):
            pass
        raise ValidationError("Revisá inicio, fin y zona horaria de la franja.")


class Closure(Span):
    court = serializers.IntegerField(min_value=1)


class Rule(serializers.Serializer):
    competition = serializers.IntegerField(min_value=1)
    phase = serializers.ChoiceField(choices=["group", "knockout"])
    duration = serializers.IntegerField(min_value=1)
    rest = serializers.IntegerField(min_value=0)
    preparation = serializers.IntegerField(min_value=0)
    buffer = serializers.IntegerField(min_value=0)
    windows = Span(many=True, allow_empty=False)


class Travel(serializers.Serializer):
    origin = serializers.IntegerField(min_value=1)
    destination = serializers.IntegerField(min_value=1)
    minutes = serializers.IntegerField(min_value=0)


class Config(serializers.Serializer):
    rules = Rule(many=True, allow_empty=False)
    blocks = Closure(many=True)
    travel = Travel(many=True)
    step = serializers.IntegerField(min_value=1)


class Slot(serializers.Serializer):
    match = serializers.IntegerField(min_value=1)
    court = serializers.IntegerField(min_value=1)
    start = serializers.CharField()
    locked = serializers.BooleanField()


class Command(serializers.Serializer):
    competitions = serializers.ListField(
        child=serializers.IntegerField(min_value=1), allow_empty=False, required=False
    )
    basis = serializers.CharField(required=False)
    action = serializers.ChoiceField(
        choices=["generate", "save", "validate", "publish"]
    )
    version = serializers.IntegerField(min_value=0)
    settings = Config()
    assignments = Slot(many=True)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


def scoped(request, pk):
    if active_role(request.user).get("role") != "organizer":
        raise PermissionDenied
    return get_object_or_404(
        Tournament.objects.filter(scope__organization__in=organizations(request.user)),
        pk=pk,
    )


def rows(candidates, locks):
    return [
        dict(
            match=s.match,
            court=s.court,
            start=instant(s.interval.start),
            end=instant(s.interval.end),
            locked=s.match in locks,
            unmarked=c.unmarked,
            missed=c.missed_preferences,
        )
        for c in candidates
        for s in (c.assignment,)
    ]


def validate_slots(inputs, slots, require_predecessors=True):
    selected = {}
    conflicts = []
    for row in slots:
        mid = row["match"]
        if mid in selected or mid not in inputs.matches:
            raise ValidationError("Partido duplicado o ajeno al torneo.")
        try:
            start = minute(row["start"])
        except (ValueError, OverflowError):
            raise ValidationError("Revisá el instante de inicio.") from None
        c = inputs.candidate(mid, row["court"], start)
        if c is None:
            conflicts.append({"match": mid, "reason": "window_or_availability"})
        else:
            selected[mid] = c
    for a, b in combinations(selected.values(), 2):
        for issue in resource_conflicts(a.assignment, b.assignment, inputs.travel):
            conflicts.append(
                {
                    "match": a.assignment.match,
                    "other": b.assignment.match,
                    "reason": issue,
                }
            )
    for mid, c in selected.items():
        for p in inputs.dependencies[mid]:
            if (p not in selected and require_predecessors) or (
                p in selected
                and selected[p].assignment.interval.end > c.assignment.interval.start
            ):
                conflicts.append({"match": mid, "other": p, "reason": "dependency"})
    return selected, conflicts


class Schedule(APIView):
    def get(self, request, pk):
        tournament = scoped(request, pk)
        from apps.registrations.offered_windows import extra_windows

        from .models import Court

        if "version" in request.query_params:
            version = serializers.IntegerField(min_value=1).run_validation(
                request.query_params["version"]
            )
            historical = get_object_or_404(
                tournament.schedules, official=True, version=version
            )
            return Response(
                {
                    "version": historical.version,
                    "assignments": historical.assignments,
                    "actor": historical.actor_id,
                    "reason": historical.reason,
                    "created_at": historical.created_at,
                }
            )
        revision = tournament.schedules.order_by("-version").first()
        changed = False
        if revision:
            current = ScheduleInput(tournament, revision.settings)
            changed = current.basis() != revision.settings.get("basis")
        return Response(
            {
                "extra_windows": extra_windows(pk),
                "resource_choices": list(
                    Court.objects.filter(active=True, club__active=True)
                    .order_by("club__name", "name")
                    .values("id", "name", "club__name")
                ),
                "preferences": current.preference_report(revision.assignments)
                if revision
                else {},
                "impact": current.changes_from_official(revision.assignments)
                if revision and not revision.official
                else [],
                "requires_review": changed,
                "state": revision.settings.get("state", "DRAFT")
                if revision
                else "UNSCHEDULED",
                "version": revision.version if revision else 0,
                "official": bool(revision and revision.official),
                "basis": revision.settings.get("basis") if revision else None,
                "settings": Config(revision.settings).data if revision else None,
                "assignments": revision.assignments if revision else [],
                "history": list(
                    tournament.schedules.filter(official=True)
                    .order_by("-version")
                    .values("version", "created_at", "reason")
                ),
                "matches": list(
                    tournament.competitions.filter(
                        draws__published=True, draws__matches__isnull=False
                    ).values(
                        "id",
                        "draws__matches__id",
                        "draws__matches__number",
                        "draws__matches__group",
                        "draws__matches__round",
                        "draws__matches__state",
                    )
                ),
            }
        )

    def post(self, request, pk):
        tournament = scoped(request, pk)
        try:
            return apply_schedule(tournament, request.user, request.data)
        except OperationalError as exc:
            if getattr(exc.__cause__, "pgcode", None) in ("55P03", "40P01"):
                return error(
                    409,
                    "busy_schedule",
                    "Otro organizador está actualizando este recurso.",
                )
            raise


@transaction.atomic
def apply_schedule(tournament, actor, payload):
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL lock_timeout = '2s'")
    tournament = Tournament.objects.select_for_update().get(pk=tournament.pk)
    data = Command(data=payload)
    data.is_valid(raise_exception=True)
    command = data.validated_data
    latest = tournament.schedules.order_by("-version").first()
    version = latest.version if latest else 0
    if version != command["version"]:
        return error(409, "stale_schedule", "Recargá la última versión del cronograma.")
    if command["action"] == "publish":
        from apps.registrations.models import Entry

        from .models import Competition

        competitions = list(
            Competition.objects.select_for_update()
            .filter(tournament=tournament)
            .order_by("pk")
        )
        list(
            Entry.objects.select_for_update()
            .filter(competition__in=[c.pk for c in competitions])
            .order_by("pk")
        )
    inputs = ScheduleInput(tournament, command["settings"])
    basis = inputs.basis()
    action = command["action"]
    if action in ("publish", "validate"):
        from apps.registrations.models import Entry

        ready = {m.draw.competition_id for m in inputs.matches.values()}
        if (
            Entry.objects.filter(publication__tournament=tournament, state="CONFIRMED")
            .exclude(competition__in=ready)
            .exists()
        ):
            return error(
                409,
                "missing_draw",
                "Hay una competencia con parejas confirmadas que todavía no tiene partidos.",
            )
        grouped = {m.draw_id for m in inputs.matches.values() if m.group}
        brackets = {m.draw_id for m in inputs.matches.values() if m.round}
        if grouped - brackets:
            return error(
                409,
                "missing_bracket",
                "Definí los cruces por posiciones de grupo antes de publicar el cronograma completo.",
            )
    if action in ("publish", "validate") and command.get("basis") != basis:
        return error(
            409,
            "stale_inputs",
            "Los recursos o participantes cambiaron. Revisá un nuevo borrador.",
        )
    if action == "publish" and (not latest or latest.official):
        return error(409, "draft_required", "Guardá un borrador antes de publicar.")
    command["settings"]["basis"] = basis
    slots = command["assignments"]
    locked = {row["match"] for row in slots if row["locked"]}
    if action == "generate":
        slots = [row for row in slots if row["locked"]]
    scope = command.get("competitions")
    if scope is not None and set(scope) - set(
        tournament.competitions.values_list("pk", flat=True)
    ):
        raise ValidationError("Elegí competencias de este torneo.")
    if action == "generate" and latest:
        protected = {
            row["match"]: row
            for row in latest.assignments
            if row["locked"]
            or inputs.matches[row["match"]].state
            not in ("READY", "WAITING_PARTICIPANTS")
            or (scope and inputs.matches[row["match"]].draw.competition_id not in scope)
        }
        protected.update(
            {row["match"]: row for row in slots if row["match"] not in protected}
        )
        slots = list(protected.values())
        locked.update(row["match"] for row in protected.values() if row["locked"])
    selected, conflicts = validate_slots(
        inputs, slots, require_predecessors=action != "generate"
    )
    status = "DRAFT"
    metrics = {}
    if action == "generate" and not conflicts:
        proposal, status, metrics = generate(inputs, selected, competitions=scope)
        if status in ("INFEASIBLE", "UNKNOWN", "MODEL_INVALID"):
            return Response(
                {
                    "status": status,
                    "metrics": metrics,
                    "version": version,
                    "pending": sorted(set(inputs.matches) - selected.keys()),
                    "assignments": rows(selected.values(), locked),
                    "conflicts": conflicts,
                }
            )
        selected = {c.assignment.match: c for c in proposal.assignments}
    assignments = rows(selected.values(), locked)
    if action == "generate" and not conflicts:
        selected, conflicts = validate_slots(inputs, assignments)
    pending = sorted(set(inputs.matches) - selected.keys())
    if conflicts or (
        action in ("publish", "validate") and (pending or not assignments)
    ):
        messages = {
            "dependency": "falta una dependencia previa",
            "participant": "solape, descanso o traslado insuficiente",
            "court": "cancha ocupada o en preparación",
            "same_day_club": "el jugador ya tiene otra sede ese día",
            "missing_travel": "falta configurar el traslado",
            "window_or_availability": "revisá las franjas, los bloqueos y la disponibilidad",
        }
        detail = [
            f"Partido {issue['match']}: {messages[issue['reason']]}."
            for issue in conflicts[:12]
        ]
        if pending:
            detail.append(f"Quedan {len(pending)} partidos por asignar.")
        return Response(
            {
                "message": " ".join(detail) or "Se requieren partidos asignados.",
                "status": "PENDING",
                "conflicts": conflicts,
                "pending": pending,
                "version": version,
            },
            status=409,
        )
    if action == "publish" and (
        assignments != latest.assignments
        or command["settings"]
        != {k: v for k, v in latest.settings.items() if k != "state"}
    ):
        return error(
            409, "draft_changed", "Guardá y revisá los cambios antes de publicarlos."
        )
    if action == "publish":
        # Serializar publicaciones que puedan compartir jugadores entre organizaciones.
        from apps.accounts.models import Player

        from .models import Court

        player_ids = set().union(
            *(c.assignment.possible_players for c in selected.values())
        )
        list(
            Court.objects.select_for_update()
            .filter(pk__in=inputs.courts)
            .order_by("pk")
        )
        list(
            Player.objects.select_for_update().filter(pk__in=player_ids).order_by("pk")
        )
        # Releer aperturas, bajas de cancha y compromisos oficiales tras obtener los locks.
        refreshed = ScheduleInput(tournament, command["settings"])
        if refreshed.basis() != basis:
            return error(
                409,
                "external_conflict",
                "Cambió la ocupación de un recurso compartido.",
            )
        command["settings"]["resources"] = [
            {
                "match": v.match,
                "court": v.court,
                "club": v.club,
                "start": v.interval.start,
                "end": v.interval.end,
                "players": sorted(v.possible_players),
                "pairs": sorted(v.possible_pairs),
                "rest": v.rest,
                "preparation": v.preparation,
                "timezone": v.timezone,
            }
            for candidate in selected.values()
            for v in (candidate.assignment,)
        ]
    previous = tournament.schedules.filter(official=True).order_by("-version").first()
    previous_slots = {r["match"]: r for r in previous.assignments} if previous else {}
    current = {r["match"]: r for r in assignments}
    for mid, match in inputs.matches.items():
        if match.state not in ("WAITING_PARTICIPANTS", "READY") and any(
            previous_slots.get(mid, {}).get(k) != current.get(mid, {}).get(k)
            for k in ("court", "start", "end")
        ):
            return error(
                409, "match_started", "Se conserva la asignación del partido iniciado."
            )
    if action in ("validate", "save", "generate", "publish"):
        if action == "publish" and previous and not command.get("reason"):
            raise ValidationError("Indicá el motivo de la reprogramación.")
        command["settings"]["state"] = (
            ("RESCHEDULED" if previous else "PUBLISHED")
            if action == "publish"
            else "VALIDATED"
            if action == "validate"
            else "PENDING"
            if pending
            else "DRAFT"
        )
        revision = tournament.schedules.create(
            version=version + 1,
            official=action == "publish",
            assignments=assignments,
            settings=command["settings"],
            actor=actor,
            reason=command.get("reason", ""),
        )
        version = revision.version
        if revision.official:
            from .schedule_notices import announce

            affected = [
                inputs.matches[mid]
                for mid, row in current.items()
                if any(
                    previous_slots.get(mid, {}).get(k) != row[k]
                    for k in ("court", "start", "end")
                )
            ]
            announce(
                affected,
                str(revision.pk),
                "Se publicaron horarios para tus partidos. Consultá tu cronograma.",
            )
    return Response(
        {
            "basis": basis,
            "version": version,
            "assignments": assignments,
            "pending": pending,
            "conflicts": [],
            "status": {"publish": "PUBLISHED", "validate": "VALIDATED"}.get(
                action, status
            ),
            "metrics": metrics,
        }
    )
