import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import AccountLink, User


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@transaction.atomic
def issue_link(user, purpose):
    user = User.objects.select_for_update().get(pk=user.pk)
    if user.is_active != (purpose == AccountLink.Purpose.RECOVER):
        raise ValidationError("Estado de cuenta inválido.")
    now = timezone.now()
    AccountLink.objects.filter(user=user, purpose=purpose, consumed_at=None).update(
        consumed_at=now
    )
    token = secrets.token_urlsafe(32)
    AccountLink.objects.create(
        user=user, purpose=purpose, digest=digest(token),
        expires_at=now + timedelta(seconds=settings.ACCOUNT_LINK_TTL),
    )
    url = f"{settings.ACCOUNT_SITE_ORIGIN}/cuenta/{purpose}#{token}"
    transaction.on_commit(lambda: send_mail(
        "Enlace de acceso a tu cuenta", url, settings.DEFAULT_FROM_EMAIL, [user.email]
    ))


@transaction.atomic
def consume_link(token, purpose, password):
    links = AccountLink.objects.filter(digest=digest(token), purpose=purpose)
    user_id = links.values_list("user_id", flat=True).first()
    invalid = ValidationError("Enlace inválido o vencido.")
    if user_id is None:
        raise invalid
    user = User.objects.select_for_update().get(pk=user_id)
    now = timezone.now()
    link = links.filter(consumed_at=None, expires_at__gt=now).first()
    if link is None or user.is_active != (purpose == AccountLink.Purpose.RECOVER):
        raise invalid
    validate_password(password, user)
    user.set_password(password)
    if purpose == AccountLink.Purpose.ACTIVATE:
        user.verified_at = now
    user.save(update_fields=["password", "verified_at"])
    link.consumed_at = now
    link.save(update_fields=["consumed_at"])
