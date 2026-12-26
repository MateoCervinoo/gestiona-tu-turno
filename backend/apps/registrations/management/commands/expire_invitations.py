from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.registrations.invitations import expire_locked
from apps.registrations.models import Entry


class Command(BaseCommand):
    help = "Cancela invitaciones vencidas y registra avisos para ambos integrantes."

    def handle(self, *args, **options):
        ids = Entry.objects.filter(
            state="WAITING_PARTNER", expires_at__lte=timezone.now()
        ).values_list("pk", flat=True)
        expired = 0
        for pk in ids.iterator():
            with transaction.atomic():
                expired += expire_locked(Entry.objects.select_for_update().get(pk=pk))
        self.stdout.write(str(expired))
