from django.conf import settings
from django.db import models
from django.db.models import Q


class Organization(models.Model):
    dev_alias = models.CharField(max_length=32, null=True, unique=True, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    contact_email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    logo_url = models.URLField(blank=True)


class TournamentScope(models.Model):
    """Identidad institucional que una futura alta de torneo deberá vincular uno a uno."""

    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)


class Grant(models.Model):
    class Kind(models.TextChoices):
        ADMIN = "admin", "Administrador"
        ORGANIZER = "organizer", "Organizador"
        FISCAL = "fiscal", "Fiscal"
        MEMBERSHIP = "membership", "Membresía"
        ASSIGNMENT = "assignment", "Asignación fiscal"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    organization = models.ForeignKey(Organization, null=True, on_delete=models.PROTECT)
    tournament = models.ForeignKey(TournamentScope, null=True, on_delete=models.PROTECT)
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="+", on_delete=models.PROTECT
    )
    granted_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=500)
    revoked_at = models.DateTimeField(null=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="+", null=True, on_delete=models.PROTECT
    )
    revocation_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(kind__in=["admin", "organizer", "fiscal"], organization=None, tournament=None)
                    | Q(kind__in=["membership", "assignment"], organization__isnull=False, tournament=None)
                    | Q(kind="assignment", organization=None, tournament__isnull=False)
                ),
                name="grant_valid_scope",
            ),
            models.UniqueConstraint(
                fields=["user", "kind", "organization", "tournament"], nulls_distinct=False,
                condition=Q(revoked_at=None), name="unique_active_grant",
            ),
        ]
