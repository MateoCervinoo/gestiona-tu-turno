from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.tournaments.models import Tournament

from .invitations import active_role, expire_locked, notify
from .models import Availability, AvailabilityRequest, Entry, Review, RevisionConsent


def conditions(snapshot, competition):
    row = next((c for c in snapshot["competitions"] if c["id"] == competition), None)
    if not row:
        return None
    return {
        k: snapshot.get(k)
        for k in (
            "dates",
            "timezone",
            "windows",
            "policy",
            "currency",
            "unit",
            "payment_hours",
        )
    } | {
        "competition": row,
    }


def publication_changed(publication):
    entries = Entry.objects.filter(
        publication__tournament_id=publication.tournament_id
    ).exclude(state__in=["CANCELLED", "REJECTED"])
    for entry in entries.select_related("publication"):
        if expire_locked(entry):
            continue
        published = conditions(publication.snapshot, entry.competition)
        if published is None:
            raise ValidationError(
                "La competencia tiene inscripciones activas. Resolvé sus bajas antes de retirarla."
            )
        occupied = entries.filter(
            competition=entry.competition, state__in=["RESERVED", "CONFIRMED"]
        ).count()
        if published["competition"]["capacity"] < occupied:
            raise ValidationError("El cupo publicado debe cubrir los lugares ocupados.")
        if published == conditions(
            entry.publication.snapshot, entry.competition
        ) and not pending_revision(entry):
            continue
        for participant in entry.participants.all():
            RevisionConsent.objects.get_or_create(
                participant=participant, publication=publication
            )
            notify(
                participant,
                f"REVISION_{publication.pk}",
                "Hay nuevas condiciones del torneo para reconfirmar.",
            )


def pending_revision(entry):
    return entry.participants.filter(
        revision_consents__publication__pk__gt=entry.publication_id
    ).exists()


@transaction.atomic
def reconfirm(user, pk, publication_id):
    if active_role(user).get("role") != "player":
        raise PermissionDenied()
    entry = get_object_or_404(Entry, pk=pk, participants__email=user.email)
    tournament = Tournament.objects.select_for_update().get(
        pk=entry.publication.tournament_id
    )
    entry = Entry.objects.select_for_update().get(pk=pk)
    if expire_locked(entry) or entry.state in ("CANCELLED", "REJECTED"):
        return entry
    if tournament.publications.latest("pk").pk != publication_id:
        raise ValidationError("Hay una publicación posterior. Recargá las condiciones.")
    member = entry.participants.get(email=user.email)
    consent = get_object_or_404(
        RevisionConsent, participant=member, publication_id=publication_id
    )
    if consent.accepted_at:
        return entry
    consent.accepted_at = timezone.now()
    consent.save(update_fields=["accepted_at"])
    if not RevisionConsent.objects.filter(
        participant__entry=entry, publication_id=publication_id, accepted_at=None
    ).exists():
        before = entry.publication.snapshot["windows"]
        after = consent.publication.snapshot["windows"]
        if before != after:

            def key(window):
                return (window["court"], window["start"], window["end"])

            indices = {key(w): i for i, w in enumerate(after)}
            clubs = {w["club"] for w in after}
            for participant in entry.participants.all():
                latest = participant.availability.order_by("-pk").first()
                if latest:
                    blocks = [
                        {
                            "index": indices[key(before[b["index"]])],
                            "status": b["status"],
                        }
                        for b in latest.blocks
                        if key(before[b["index"]]) in indices
                    ]
                    Availability.objects.create(
                        participant=participant,
                        actor=user,
                        blocks=blocks,
                        clubs=[c for c in latest.clubs if c in clubs],
                    )
            AvailabilityRequest.objects.filter(
                participant__entry=entry, status="PENDING"
            ).update(status="SUPERSEDED")
        entry.publication_id = publication_id
        entry.save(update_fields=["publication"])
        Review.objects.create(
            entry=entry,
            actor=user,
            action="revision_accepted",
            reason=str(publication_id),
        )
        if entry.state == "WAITLISTED":
            from .review import promote

            promote(tournament, entry.competition)
            entry.refresh_from_db()
    return entry
