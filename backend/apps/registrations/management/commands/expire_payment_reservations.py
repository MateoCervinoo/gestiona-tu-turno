from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.registrations.models import Entry
from apps.registrations.payments import announce
from apps.tournaments.models import Tournament


class Command(BaseCommand):
    help = "Avisa del vencimiento de pago. El organizador conserva la decisión de baja."

    def handle(self, *args, **options):
        due = Entry.objects.filter(state="RESERVED", reserved_until__lte=timezone.now())
        for pk, tournament in due.values_list(
            "pk", "publication__tournament_id"
        ).iterator():
            with transaction.atomic():
                Tournament.objects.select_for_update().get(pk=tournament)
                entry = due.select_for_update().filter(pk=pk).first()
                if entry:
                    announce(
                        entry,
                        "PAYMENT_EXPIRED",
                        "Venció el plazo de pago. La organización revisará la reserva.",
                    )
