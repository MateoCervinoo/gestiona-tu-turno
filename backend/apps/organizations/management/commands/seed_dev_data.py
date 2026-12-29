from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.dev_accounts import ALIASES, enabled
from apps.accounts.models import CatalogValue, Player, User
from apps.organizations.models import Grant, Organization


class Command(BaseCommand):
    help = "Prepara cuentas ficticias en desarrollo local."

    def add_arguments(self, parser):
        parser.add_argument("--payments", action="store_true")
        parser.add_argument("--competitions", action="store_true")
        parser.add_argument("--schedules", action="store_true")
        parser.add_argument("--schedule-examples", action="store_true")
        parser.add_argument("--registrations", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        if not enabled() or not settings.DEV_ACCOUNT_PASSWORD:
            raise CommandError("Se requiere configuración explícita de desarrollo local.")
        accounts = {}
        for alias in ALIASES:
            email = f"{alias}@dev.example.invalid"
            user = User.objects.filter(dev_alias=alias).first()
            if user is None:
                if User.objects.filter(email__iexact=email).exists():
                    raise CommandError("Una identidad reservada ya está ocupada.")
                user = User(email=email, verified_at=timezone.now(), dev_alias=alias)
                user.set_password(settings.DEV_ACCOUNT_PASSWORD)
                user.save()
            accounts[alias] = user

        def grant(alias, kind, organization=None):
            Grant.objects.get_or_create(user=accounts[alias], kind=kind, organization=organization,
                                        revoked_at=None, defaults={"granted_by": accounts["admin"],
                                                                   "reason": "Desarrollo local"})

        grant("admin", "admin")
        grant("multirrol", "organizer")
        genders, categories = [
            list(CatalogValue.objects.filter(kind=kind, active=True).order_by("position", "pk")[:count])
            for kind, count in (("gender", 2), ("category", 4))
        ]
        if len(genders) < 2 or len(categories) < 4:
            raise CommandError("Se requieren dos géneros y cuatro categorías activos.")
        for i in (1, 2):
            org, _ = Organization.objects.get_or_create(dev_alias=f"org-{i}", defaults={
                "name": f"Organización de prueba {i}", "contact_email": f"org-{i}@dev.example.invalid"})
            grant(f"organizador-{i}", "organizer")
            grant(f"organizador-{i}", "membership", org)
            grant("multirrol", "membership", org)
            grant(f"fiscal-{i}", "fiscal")
            grant(f"fiscal-{i}", "assignment", org)
        for i, alias in enumerate(("jugador-1", "jugador-2", "jugador-3", "jugador-4", "multirrol")):
            Player.objects.get_or_create(user=accounts[alias], defaults={
                "first_name": "Jugador", "last_name": f"Ficticio {i+1}", "birth_date": date(2000, 1, 1),
                "gender": genders[i % 2], "category": categories[i % 4]})
        if options.get("registrations"):
            from apps.registrations.dev_scenario import seed_registration_tournament

            seed_registration_tournament(accounts["admin"])
        if options.get("payments"):
            from apps.registrations.dev_payments import seed_payments

            seed_payments(accounts)
        if options.get("competitions"):
            from apps.tournaments.dev_competitions import (
                seed_competitions,
                seed_injury_example,
                seed_played_competition,
            )

            seed_competitions(accounts)
            seed_played_competition(accounts)
            seed_injury_example(accounts)
        if options.get("schedules") or options.get("schedule_examples"):
            from apps.tournaments.dev_schedules import seed_schedules

            seed_schedules(accounts)
            if options.get("schedule_examples"):
                from apps.tournaments.dev_schedules import seed_schedule_examples

                seed_schedule_examples(accounts)
        self.stdout.write("Datos ficticios disponibles.")
