from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import PaymentMail


@transaction.atomic
def deliver(pk):
    item = PaymentMail.objects.select_for_update().get(pk=pk)
    if item.delivered_at:
        return False
    try:
        sent = send_mail(
            "Cronograma del torneo" if item.notice.recipient_id else "Inscripción al torneo",
            item.message,
            settings.DEFAULT_FROM_EMAIL,
            [item.notice.recipient.user.email if item.notice.recipient_id else item.notice.participant.email],
        )
    except (OSError, SMTPException):
        return False
    if sent:
        item.delivered_at = timezone.now()
        item.save(update_fields=["delivered_at"])
    return bool(sent)
