"""Avisos oficiales por destinatario efectivo, con deduplicación en la transacción."""

from apps.registrations.invitations import notify

from .models import ScheduleRevision
from .replacements import current_player


def announce(matches, key, message, extra=()):
    recipients = {player.pk: (member, player) for member, player in extra}
    for match in matches:
        for entry in (match.left, match.right):
            if entry:
                for member in entry.participants.select_related("player__user"):
                    player = current_player(member)
                    if player:
                        recipients[player.pk] = member, player
    for member, player in recipients.values():
        notify(member, f"schedule-{key}-{player.pk}", message, recipient=player)


def announce_match(match, event, extra=()):
    revision = (
        ScheduleRevision.objects.filter(
            tournament_id=match.draw.competition.tournament_id, official=True
        )
        .order_by("-version")
        .first()
    )
    if revision and any(row["match"] == match.pk for row in revision.assignments):
        announce(
            [match],
            f"{event}-{match.pk}-{match.version}",
            "Se actualizó un partido de tu cronograma oficial.",
            extra,
        )
