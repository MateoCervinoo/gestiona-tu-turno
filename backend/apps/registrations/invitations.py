import secrets
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.links import digest
from apps.organizations.context import context
from apps.tournaments.models import Tournament
from apps.tournaments.views import effective_state

from .models import Entry, Notice, Participant, PaymentMail
from .payment_mail import deliver


def notify(participant, event, message, *, economic=False, recipient=None):
    notice, created = Notice.objects.get_or_create(participant=participant, event=event, defaults={"recipient":recipient})
    if created and (economic or recipient is not None):
        item = PaymentMail.objects.create(notice=notice, message=message)
        transaction.on_commit(lambda: deliver(item.pk), robust=True)
    elif created:
        transaction.on_commit(
            lambda: send_mail(
                "Inscripción al torneo",
                message,
                settings.DEFAULT_FROM_EMAIL,
                [participant.email],
            )
        )


def active_role(user):
    return context(user).selected or {}


def latest_competition(tournament, competition):
    if effective_state(tournament) != "REGISTRATION_OPEN":
        raise ValidationError("La inscripción está cerrada.")
    publication = tournament.publications.latest("pk")
    if not any(
        row["id"] == competition for row in publication.snapshot["competitions"]
    ):
        raise ValidationError("La competencia no pertenece a la publicación vigente.")
    return publication


@transaction.atomic
def invite(user, tournament_id, competition, partner_email, first_email=None):
    tournament = get_object_or_404(
        Tournament.objects.select_for_update(), pk=tournament_id
    )
    role = active_role(user)
    assisted = (
        role.get("role") == "organizer"
        and role.get("organization") == tournament.scope.organization_id
    )
    if assisted:
        if not first_email:
            raise ValidationError("Ingresá ambos integrantes.")
    elif role.get("role") == "player" and first_email is None:
        first_email = user.email
    else:
        raise PermissionDenied()
    emails = [email.strip().lower() for email in (first_email, partner_email)]
    if emails[0] == emails[1]:
        raise ValidationError("Elegí dos integrantes distintos.")
    publication = latest_competition(tournament, competition)
    now = timezone.now()
    pending = Entry.objects.filter(
        creator=user,
        publication=publication,
        competition=competition,
        state="WAITING_PARTNER",
        expires_at__gt=now,
    )
    existing = (
        pending.filter(participants__email=emails[0])
        .filter(participants__email=emails[1])
        .first()
    )
    if existing:
        return existing
    entry = Entry.objects.create(
        agreed_publication=publication,
        publication=publication,
        competition=competition,
        creator=user,
        expires_at=now + timedelta(hours=publication.snapshot["invitation_hours"]),
    )
    add_pair(entry, emails, None if assisted else user)
    return entry


def add_pair(entry, emails, user):
    now = timezone.now()
    for email in emails:
        own = user is not None and email == user.email
        token = None if own else secrets.token_urlsafe(32)
        participant = Participant.objects.create(
            entry=entry,
            email=email,
            player=user.player if own else None,
            consented_at=now if own else None,
            token_digest=digest(token) if token else None,
        )
        if token:
            notify(
                participant,
                "INVITED",
                f"{settings.ACCOUNT_SITE_ORIGIN}/inscripciones?invitacion={entry.pk}#{token}",
            )
    return entry


def expire_locked(entry):
    if entry.state != "WAITING_PARTNER" or timezone.now() < entry.expires_at:
        return False
    entry.state = "CANCELLED"
    entry.save(update_fields=["state"])
    for participant in entry.participants.all():
        notify(participant, "EXPIRED", "La invitación venció.")
    return True


@transaction.atomic
def consent(user, token):
    if active_role(user).get("role") != "player":
        raise PermissionDenied()
    participant = get_object_or_404(
        Participant, token_digest=digest(token), email=user.email
    )
    tournament = Tournament.objects.select_for_update().get(
        pk=participant.entry.publication.tournament_id
    )
    entry = Entry.objects.select_for_update().get(pk=participant.entry_id)
    return finish_consent(entry, participant, user.player, tournament)


def finish_consent(entry, participant, player, tournament):
    if expire_locked(entry) or entry.state == "CANCELLED":
        return entry
    if entry.state != "WAITING_PARTNER":
        raise ValidationError("La invitación ya fue utilizada.")
    publication = latest_competition(tournament, entry.competition)
    from .revisions import pending_revision

    if publication.pk != entry.publication_id and pending_revision(entry):
        raise ValidationError("La publicación cambió. Revisá las condiciones actuales.")
    participant.refresh_from_db()
    if participant.consented_at:
        raise ValidationError("La invitación ya fue utilizada.")
    participant.player = player
    participant.consented_at = timezone.now()
    participant.token_digest = None
    participant.save(update_fields=["player", "consented_at", "token_digest"])
    if not entry.participants.filter(consented_at=None).exists():
        from .review import check_pair

        check_pair(entry)
        competing = (
            Participant.objects.filter(
                player_id__in=entry.participants.values("player_id"),
                entry__competition=entry.competition,
            )
            .exclude(entry=entry)
            .exclude(entry__state__in=["WAITING_PARTNER", "CANCELLED", "REJECTED"])
        )
        if competing.exists():
            raise ValidationError("Un integrante ya participa en esta competencia.")
        entry.state = "SUBMITTED"
        entry.submitted_at = timezone.now()
        entry.save(update_fields=["state", "submitted_at"])
    return entry


@transaction.atomic
def consent_inbox(user, pk, member):
    if active_role(user).get("role") != "player":
        raise PermissionDenied()
    participant = get_object_or_404(
        Participant, pk=member, entry_id=pk, email=user.email
    )
    tournament = Tournament.objects.select_for_update().get(
        pk=participant.entry.publication.tournament_id
    )
    entry = Entry.objects.select_for_update().get(pk=pk)
    return finish_consent(entry, participant, user.player, tournament)
