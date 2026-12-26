from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.tournaments.models import Tournament

from .invitations import active_role, add_pair, finish_consent, latest_competition
from .models import Alternative, Entry, Review
from .review import fiscal_scope


@transaction.atomic
def propose(user, pk, competition, reason):
    role = active_role(user)
    allowed = Entry.objects.filter(
        Q(state="REJECTED") | Q(state="RESERVED", cases__status="REJECTED")
    ).distinct()
    if role.get("role") == "organizer" and role.get("organization"):
        allowed = allowed.filter(
            publication__tournament__scope__organization_id=role["organization"]
        )
    elif role.get("role") == "fiscal":
        allowed = allowed.filter(
            fiscal_scope(user), cases__assigned=user, cases__status="REJECTED"
        ).exclude(participants__player__user=user)
    else:
        raise PermissionDenied()
    original = get_object_or_404(allowed, pk=pk)
    tournament = Tournament.objects.select_for_update().get(
        pk=original.publication.tournament_id
    )
    if (
        original.competition == competition
        or original.alternatives.filter(replacement__state="WAITING_PARTNER").exists()
    ):
        raise ValidationError(
            "Elegí otra competencia y resolvé cualquier propuesta abierta."
        )
    publication = latest_competition(tournament, competition)
    entry = Entry.objects.create(
        agreed_publication=publication,
        publication=publication,
        competition=competition,
        creator=user,
        expires_at=timezone.now() + timedelta(hours=24),
    )
    Alternative.objects.create(
        original=original, replacement=entry, actor=user, reason=reason
    )
    add_pair(
        entry,
        original.participants.order_by("pk").values_list("email", flat=True),
        None,
    )
    for participant in entry.participants.all():
        participant.player_id = original.participants.get(
            email=participant.email
        ).player_id
        participant.save(update_fields=["player"])
    return entry


@transaction.atomic
def record_acceptance(user, pk, member):
    role = active_role(user)
    if role.get("role") != "organizer" or not role.get("organization"):
        raise PermissionDenied()
    entries = Entry.objects.filter(
        publication__tournament__scope__organization_id=role["organization"],
        proposal__isnull=False,
    )
    entry = get_object_or_404(entries, pk=pk)
    tournament = Tournament.objects.select_for_update().get(
        pk=entry.publication.tournament_id
    )
    entry = entries.select_for_update(of=("self",)).get(pk=pk)
    participant = get_object_or_404(entry.participants, pk=member)
    if participant.consented_at:
        return entry
    identity = get_object_or_404(
        User, email=participant.email, verified_at__isnull=False
    )
    result = finish_consent(entry, participant, identity.player, tournament)
    if result.state != "CANCELLED":
        Review.objects.create(
            entry=entry,
            actor=user,
            action="whatsapp_acceptance",
            reason=str(participant.pk),
        )
    return result
