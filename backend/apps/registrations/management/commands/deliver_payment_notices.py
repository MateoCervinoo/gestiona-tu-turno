from django.core.management.base import BaseCommand

from apps.registrations.models import PaymentMail
from apps.registrations.payment_mail import deliver


class Command(BaseCommand):
    help = "Reintenta correos pendientes de pagos y reservas."

    def handle(self, *args, **options):
        ids = PaymentMail.objects.filter(delivered_at=None).values_list("pk", flat=True)
        self.stdout.write(str(sum(deliver(pk) for pk in ids.iterator())))
