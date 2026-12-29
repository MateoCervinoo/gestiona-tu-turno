from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.organizations.models import Grant
from apps.tournaments.models import Competition, Tournament

from .eligibility import requires_age_exception, start_date
from .invitations import active_role, notify
from .models import Entry, FiscalCase, Review
from .revisions import pending_revision


def fiscal_scope(user):
    assignments = Grant.objects.filter(user=user, kind="assignment", revoked_at=None)
    return Q(
        publication__tournament__scope__organization_id__in=assignments.values(
            "organization_id"
        )
    ) | Q(publication__tournament__scope_id__in=assignments.values("tournament_id"))


def fiscal_required(entry, tournament):
    users = entry.participants.values("player__user_id")
    grants = Grant.objects.filter(revoked_at=None, user_id__in=users)
    return grants.filter(
        kind="organizer",
        user_id__in=grants.filter(
            kind="membership",
            organization=tournament.scope.organization_id,
        ).values("user_id"),
    ).exists()


def competition_data(entry):
    return next(
        c
        for c in entry.publication.snapshot["competitions"]
        if c["id"] == entry.competition
    )


def check_pair(entry):
    members = list(entry.participants.select_related("player__gender"))
    return check_players(entry, [m.player for m in members])


def check_players(entry, players):
    rules = competition_data(entry)["division"]["parameters"]
    genders = sorted(
        player.gender.revisions.order_by("pk").values_list("label", flat=True).first()
        or player.gender.label
        for player in players
    )
    composition = rules["composition"]
    if composition == "mixta" and genders != ["Femenino", "Masculino"]:
        raise ValidationError(
            "La división mixta requiere un integrante masculino y otro femenino."
        )
    if composition == "femenino" and genders != ["Femenino", "Femenino"]:
        raise ValidationError(
            "Los integrantes no cumplen la composición de la división."
        )
    return any(
        requires_age_exception(
            player.birth_date, start_date(entry.publication.snapshot), rules
        )
        for player in players
    )


def compatible_windows(entry):
    from .offered_windows import availability_windows

    windows = availability_windows(entry.publication)
    possible = set(range(len(windows)))
    for member in entry.participants.all():
        prefs = member.availability.order_by("-pk").first()
        if prefs:
            possible.difference_update(
                b["index"] for b in prefs.blocks if b["status"] == "impossible"
            )
    return bool(possible)


def eligible_for_approval(entry, tournament):
    if check_pair(entry) and not entry.reviews.filter(action="age_exception").exists():
        raise ValidationError("Se requiere autorización de edad del organizador.")
    others = Entry.objects.filter(
        publication__tournament=tournament,
        participants__player_id__in=entry.participants.values("player_id"),
        state__in=["RESERVED", "WAITLISTED", "CONFIRMED"],
    ).exclude(pk=entry.pk)
    if others.filter(competition=entry.competition).exists():
        raise ValidationError("Un integrante ya ocupa otro lugar en esta competencia.")
    if others.exists():
        if not entry.reviews.filter(action="multiple").exists():
            raise ValidationError("Se requiere autorización de participación múltiple.")
        for candidate in [entry, *others.distinct()]:
            if not compatible_windows(candidate):
                raise ValidationError(
                    "La pareja no comparte ningún bloque posible para esta participación."
                )


def promote(tournament, competition):
    list(
        Competition.objects.select_for_update().filter(
            tournament=tournament, pk=competition
        )
    )
    current = tournament.publications.latest("pk").snapshot
    rule = next((c for c in current["competitions"] if c["id"] == competition), None)
    if not rule:
        return
    entries = Entry.objects.filter(
        publication__tournament=tournament, competition=competition
    )
    available = (
        rule["capacity"] - entries.filter(state__in=["RESERVED", "CONFIRMED"]).count()
    )
    if available <= 0:
        return
    for entry in entries.filter(state="WAITLISTED").order_by("submitted_at", "pk"):
        if pending_revision(entry):
            continue
        try:
            eligible_for_approval(entry, tournament)
        except ValidationError:
            continue
        if available <= 0:
            break
        available -= 1
        entry.state = "RESERVED"
        entry.reserved_until = timezone.now() + timedelta(
            hours=entry.publication.snapshot["payment_hours"]
        )
        entry.save(update_fields=["state", "reserved_until"])
        for participant in entry.participants.all():
            notify(
                participant,
                "RESERVED",
                "Tu pareja tiene una reserva de cupo. Consultá Pagos para ver el plazo y las instrucciones.",
                economic=True,
            )


@transaction.atomic
def review(user, pk, action, reason):
    role = active_role(user)
    entries = Entry.objects.all()
    if role.get("role") == "organizer" and role.get("organization"):
        entries = entries.filter(
            publication__tournament__scope__organization=role["organization"]
        )
    elif role.get("role") == "fiscal":
        entries = entries.filter(fiscal_scope(user)).exclude(
            participants__player__user=user
        )
    elif role.get("role") == "player" and action == "appeal":
        entries = entries.filter(participants__player__user=user)
    elif role.get("role") == "admin":
        pass
    else:
        raise PermissionDenied()
    initial = get_object_or_404(entries, pk=pk)
    tournament = Tournament.objects.select_for_update().get(
        pk=initial.publication.tournament_id
    )
    entry = get_object_or_404(entries.select_for_update(), pk=pk)
    organizer = role["role"] == "organizer"
    case = entry.cases.filter(resolved_at=None).first()
    fiscal = role["role"] == "fiscal"
    if fiscal:
        if (
            not case
            or case.status == "ADMIN_REVIEW"
            or case.assigned_id not in (None, user.pk)
        ):
            raise PermissionDenied()
        case.assigned = user
        case.save(update_fields=["assigned"])
    if (
        action == "appeal"
        and (organizer or role["role"] in ("admin", "player"))
        and not case
    ):
        prior = entry.cases.filter(resolved_at__isnull=False).order_by("-pk").first()
        if not prior or not reason.strip():
            raise ValidationError(
                "Se requiere un caso resuelto y un motivo de revisión."
            )
        FiscalCase.objects.create(entry=entry, review_of=prior, status="ADMIN_REVIEW")
    elif (
        action in ("resolve_appeal", "reopen_review")
        and role["role"] == "admin"
        and case
        and case.status == "ADMIN_REVIEW"
        and reason.strip()
    ):
        if entry.participants.filter(player__user=user).exists():
            raise PermissionDenied()
        case.status = "RESOLVED"
        case.resolved_at = timezone.now()
        case.assigned = user
        case.save()
        if action == "reopen_review":
            FiscalCase.objects.create(entry=entry, review_of=case)
            if entry.state not in ("RESERVED", "CONFIRMED"):
                entry.state = "FISCAL_REQUESTED"
    elif action == "take" and fiscal and case.status == "REQUESTED":
        case.status = "IN_REVIEW"
        case.save(update_fields=["status"])
    elif (
        action in ("needs_info", "provisional")
        and fiscal
        and case.status != "ADMIN_REVIEW"
        and reason.strip()
    ):
        case.status = action.upper()
        case.save(update_fields=["status"])
    elif (
        action == "info"
        and organizer
        and case
        and case.status == "NEEDS_INFO"
        and reason.strip()
    ):
        case.status = "IN_REVIEW"
        case.save(update_fields=["status"])
    elif (
        action == "cancel"
        and organizer
        and entry.state in ("RESERVED", "WAITLISTED", "CONFIRMED")
    ):
        if (
            entry.state == "CONFIRMED" or entry.transfers.exists()
        ) and not reason.strip():
            raise ValidationError(
                "Registrá el motivo de la baja según la política pactada."
            )
        entry.state = "CANCELLED"
        if case:
            case.status = "CANCELLED"
            case.resolved_at = timezone.now()
            case.save(update_fields=["status", "resolved_at"])
    elif (
        action == "refer"
        and organizer
        and entry.state in ("SUBMITTED", "RESERVED")
        and not case
    ):
        FiscalCase.objects.create(entry=entry)
        if entry.state == "SUBMITTED":
            entry.state = "FISCAL_REQUESTED"
    elif (
        action in ("age_exception", "multiple")
        and organizer
        and entry.state in ("SUBMITTED", "FISCAL_REQUESTED")
    ):
        if not reason.strip():
            raise ValidationError("Ingresá el motivo de la autorización.")
    elif action in ("approve", "reject") and (
        (organizer and entry.state == "SUBMITTED" and not case)
        or (
            fiscal
            and case.status != "ADMIN_REVIEW"
            and entry.state in ("FISCAL_REQUESTED", "RESERVED", "CONFIRMED")
        )
    ):
        if organizer and fiscal_required(entry, tournament):
            raise ValidationError("Esta pareja requiere fiscal independiente.")
        if action == "approve":
            if pending_revision(entry):
                raise ValidationError(
                    "Ambos jugadores deben aceptar las condiciones vigentes."
                )
            eligible_for_approval(entry, tournament)
        if fiscal:
            case.status = "APPROVED" if action == "approve" else "REJECTED"
            case.resolved_at = timezone.now()
            case.save()
        if entry.state not in ("RESERVED", "CONFIRMED"):
            entry.state = "WAITLISTED" if action == "approve" else "REJECTED"
    else:
        raise ValidationError("La acción no corresponde al estado o rol actual.")
    Review.objects.create(entry=entry, actor=user, action=action, reason=reason)
    entry.save(update_fields=["state"])
    if action in ("approve", "cancel"):
        promote(tournament, entry.competition)
        entry.refresh_from_db()
    if action in ("approve", "reject", "cancel"):
        for participant in entry.participants.all():
            notify(
                participant,
                action.upper(),
                {
                    "approve": "Preinscripción aprobada.",
                    "reject": "Preinscripción rechazada.",
                    "cancel": "Baja confirmada.",
                }[action],
                economic=action in ("approve", "cancel"),
            )
    return entry
