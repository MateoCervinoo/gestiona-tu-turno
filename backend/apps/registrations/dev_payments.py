from datetime import timedelta
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from django.utils import timezone

from apps.tournaments.models import Publication

from .dev_scenario import seed_registration_tournament
from .models import BankAccount, Entry, Participant, Review


def seed_payments(accounts):
    scenarios = (
        "pendiente",
        "parcial",
        "completo",
        "en revisión",
        "rechazado",
        "vencida",
        "tardío",
        "excedente",
        "cancelada",
        "devolución parcial",
        "devolución total",
        "sin costo",
    )
    now = timezone.now()
    for index, scenario in enumerate(scenarios):
        org = index % 2 + 1
        key = uuid5(NAMESPACE_URL, f"padelid.local/test/payments/{index}")
        if Publication.objects.filter(key=key).exists():
            continue
        seed_registration_tournament(
            accounts["admin"],
            key=key,
            organization=f"org-{org}",
            price=0 if scenario == "sin costo" else 10000,
            name=f"Pagos de prueba · {scenario}",
        )
        publication = Publication.objects.get(key=key)
        organization = publication.tournament.scope.organization
        BankAccount.objects.get_or_create(
            organization=organization,
            defaults={
                "alias": f"prueba.org.{org}",
                "holder": f"Organización ficticia {org}",
            },
        )
        owner = accounts[f"organizador-{org}"]
        deadline = now + timedelta(
            hours=-1 if scenario in ("vencida", "tardío") else 24
        )
        cancelled = scenario in ("cancelada", "devolución parcial", "devolución total")
        state = (
            "CANCELLED"
            if cancelled
            else "CONFIRMED"
            if scenario in ("completo", "sin costo")
            else "RESERVED"
        )

        def pair(first, state, deadline):
            entry = Entry.objects.create(
                publication=publication,
                agreed_publication=publication,
                competition=publication.snapshot["competitions"][0]["id"],
                creator=accounts[f"jugador-{first}"],
                submitted_at=now,
                expires_at=now,
                reserved_until=deadline,
                state=state,
            )
            for n in (first, first + 1):
                user = accounts[f"jugador-{n}"]
                Participant.objects.create(
                    entry=entry, player=user.player, email=user.email, consented_at=now
                )
            Review.objects.create(
                entry=entry,
                actor=owner,
                action="approve",
                reason="Escenario de desarrollo",
            )
            return entry

        entry = pair(1, state, deadline)
        if cancelled or state == "CONFIRMED":
            Review.objects.create(
                entry=entry,
                actor=owner,
                action="cancel" if cancelled else "confirm",
                reason="Operación ficticia de desarrollo",
            )
        if scenario == "pendiente":
            pair(3, "WAITLISTED", None)
        if scenario in ("pendiente", "vencida", "sin costo", "cancelada"):
            continue
        status = (
            "REJECTED"
            if scenario == "rechazado"
            else "PENDING"
            if scenario in ("en revisión", "tardío")
            else "APPROVED"
        )
        movement = entry.transfers.create(
            organization=organization,
            payer=accounts["jugador-1"],
            submitted_by=accounts["jugador-1"],
            amount=Decimal({"parcial": "40", "excedente": "120"}.get(scenario, "100")),
            key=key,
            reference=f"FICTICIO-{index}",
            status=status,
            late=scenario == "tardío",
            reviewer=owner if status != "PENDING" else None,
            reviewed_at=now if status != "PENDING" else None,
            reason="Referencia ficticia ilegible" if status == "REJECTED" else "",
            proof=bytes.fromhex(
                "89504e470d0a1a0a0000000d4948445200000001000000010804000000b51c0c020000000b4944415478da6364f80f00010501012718e3660000000049454e44ae426082"
            ),
            content_type="image/png",
        )
        entry.availability_locked_at = now
        entry.save(update_fields=["availability_locked_at"])
        if scenario.startswith("devolución"):
            movement.refunds.create(
                actor=owner,
                amount=Decimal("100" if scenario.endswith("total") else "30"),
                reason="Devolución ficticia según política de prueba",
                key=key,
            )
