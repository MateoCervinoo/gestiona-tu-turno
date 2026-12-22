from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.accounts.models import User
from apps.organizations.models import Grant


class Command(BaseCommand):
    help = "Autoriza al primer administrador a partir de una cuenta ya activada."

    def add_arguments(self, parser):
        parser.add_argument("user_id", type=int)

    @transaction.atomic
    def handle(self, user_id, **options):
        with connection.cursor() as cursor:
            cursor.execute("LOCK TABLE organizations_grant IN SHARE ROW EXCLUSIVE MODE")
        if Grant.objects.filter(kind=Grant.Kind.ADMIN).exists():
            raise CommandError("La administración inicial ya fue configurada.")
        user = User.objects.filter(pk=user_id, verified_at__isnull=False).first()
        if user is None:
            raise CommandError("Se requiere una cuenta verificada.")
        Grant.objects.create(user=user, kind=Grant.Kind.ADMIN, granted_by=user, reason="Inicialización local")
