from decimal import Decimal

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.tournaments.models import Tournament

from .invitations import active_role, notify
from .models import Entry, Refund, Review, Transfer
from .revisions import pending_revision


def scope(user):
    ctx = active_role(user)
    rows = Entry.objects.all()
    if ctx.get("role") == "player":
        return rows.filter(participants__player__user=user)
    if ctx.get("role") == "organizer" and ctx.get("organization"):
        return rows.filter(
            publication__tournament__scope__organization=ctx["organization"]
        )
    if ctx.get("role") == "admin":
        return rows
    raise PermissionDenied()


def locked(user, pk):
    rows = scope(user)
    tournament = get_object_or_404(rows, pk=pk).publication.tournament_id
    Tournament.objects.select_for_update().get(pk=tournament)
    return get_object_or_404(rows.select_for_update(of=("self",)), pk=pk)


def terms(entry):
    publication = entry.agreed_publication or entry.publication
    snapshot = publication.snapshot
    row = next(c for c in snapshot["competitions"] if c["id"] == entry.competition)
    unit = snapshot["unit"]
    total = Decimal(row["effective_price"]).scaleb(-2) * (2 if unit == "player" else 1)
    return total, unit, snapshot["policy"]


def balances(entry):
    total, _, _ = terms(entry)
    amounts = entry.transfers.values_list("status", "amount")
    reported = sum(
        (value for status, value in amounts if status != "REJECTED"), Decimal(0)
    )
    approved = sum(
        (value for status, value in amounts if status == "APPROVED"), Decimal(0)
    )
    refunds = sum(
        Refund.objects.filter(transfer__entry=entry).values_list("amount", flat=True),
        Decimal(0),
    )
    net = approved - refunds
    return dict(
        total=total,
        reported=reported,
        validated=net,
        refunded=refunds,
        pending=max(Decimal(0), total - net),
        excess=max(Decimal(0), net - total),
    )


def payment_state(money):
    if money["excess"]:
        return "OVERPAID"
    if not money["total"]:
        return "FREE"
    if not money["pending"]:
        return "PAID"
    if money["validated"]:
        return "PARTIAL"
    return "UNPAID"


def sporting_clear(entry):
    latest = entry.cases.exclude(status="RESOLVED").order_by("-pk").first()
    return (
        (not latest or latest.status == "APPROVED")
        and not pending_revision(entry)
        and entry.participants.filter(consented_at__isnull=False).count() == 2
    )


def may_report(entry):
    if not entry.reserved_until or not terms(entry)[0]:
        return False
    if entry.state == "CANCELLED":
        return entry.reserved_until <= timezone.now()
    return entry.state == "RESERVED" and sporting_clear(entry)


def announce(entry, event, message):
    for member in entry.participants.all():
        notify(member, event, message, economic=True)


def confirm(entry, *, accept_excess=False):
    if (
        entry.state != "RESERVED"
        or not entry.reserved_until
        or entry.reserved_until <= timezone.now()
        or not sporting_clear(entry)
    ):
        return
    money = balances(entry)
    if money["validated"] == money["total"] or (accept_excess and money["excess"] > 0):
        entry.state = "CONFIRMED"
        entry.save(update_fields=["state"])
        announce(entry, "CONFIRMED", "Tu inscripción está confirmada.")


@transaction.atomic
def submit(user, pk, data, proof, content_type):
    entry = locked(user, pk)
    data = data.copy()
    payer_id = data.pop("payer_id", user.pk)
    role = active_role(user)["role"]
    if role == "player" and payer_id != user.pk:
        raise PermissionDenied()
    if role != "player" and not data.get("submission_reason"):
        raise ValidationError("Indicá el motivo de la presentación asistida.")
    if not entry.participants.filter(
        player__user_id=payer_id, consented_at__isnull=False
    ).exists():
        raise ValidationError("Elegí un integrante de la pareja.")
    prior = entry.transfers.filter(key=data["key"]).first()
    if prior:
        if (
            prior.submitted_by_id or prior.payer_id,
            prior.payer_id,
            prior.amount,
            prior.reference,
            prior.submission_reason,
            bytes(prior.proof),
        ) != (
            user.pk,
            payer_id,
            data["amount"],
            data["reference"],
            data.get("submission_reason", ""),
            proof,
        ):
            raise ValidationError("La clave ya corresponde a otra presentación.")
        return prior
    if not may_report(entry):
        raise ValidationError("La inscripción no está habilitada para registrar pagos.")
    now = timezone.now()
    movement = Transfer.objects.create(
        entry=entry,
        payer_id=payer_id,
        submitted_by=user,
        proof=proof,
        content_type=content_type,
        late=now >= entry.reserved_until,
        organization_id=entry.publication.tournament.scope.organization_id,
        **data,
    )
    if not entry.availability_locked_at:
        entry.availability_locked_at = now
        entry.save(update_fields=["availability_locked_at"])
    announce(entry, f"RECEIVED_{movement.pk}", "Comprobante recibido para revisión.")
    return movement


@transaction.atomic
def decide(user, pk, transfer, action, reason, amount=None, key=None):
    if active_role(user).get("role") not in ("organizer", "admin"):
        raise PermissionDenied()
    entry = locked(user, pk)
    movement = get_object_or_404(entry.transfers.defer("proof"), pk=transfer)
    if action == "refund":
        if movement.status != "APPROVED" or not reason or not amount or not key:
            raise ValidationError(
                "La devolución requiere un pago validado, importe, clave y motivo."
            )
        prior = movement.refunds.filter(key=key).first()
        if prior:
            if (prior.amount, prior.reason, prior.actor_id) != (
                amount,
                reason,
                user.pk,
            ):
                raise ValidationError("La clave ya corresponde a otra devolución.")
            return
        if amount > movement.amount - sum(
            movement.refunds.values_list("amount", flat=True)
        ):
            raise ValidationError("La devolución supera el importe disponible.")
        refund = movement.refunds.create(
            actor=user, amount=amount, reason=reason, key=key
        )
        announce(entry, f"REFUND_{refund.pk}", "Se registró una devolución.")
        return
    status = {"approve": "APPROVED", "reject": "REJECTED"}[action]
    if movement.status == status and movement.reason == reason:
        return
    if movement.status != "PENDING":
        raise ValidationError("El comprobante ya fue revisado.")
    exceptional = (
        movement.late
        or movement.amount > balances(entry)["pending"]
        or entry.state != "RESERVED"
        or entry.reserved_until <= timezone.now()
    )
    if (
        exceptional or action == "reject" or active_role(user)["role"] == "admin"
    ) and not reason:
        raise ValidationError("Indicá el motivo de la decisión.")
    movement.status, movement.reason = status, reason
    movement.reviewer, movement.reviewed_at = user, timezone.now()
    try:
        with transaction.atomic():
            movement.save(update_fields=["status", "reason", "reviewer", "reviewed_at"])
    except IntegrityError:
        raise ValidationError("La referencia bancaria ya fue validada.") from None
    event = status
    message = "Comprobante rechazado."
    if action == "approve":
        message = "Pago validado. Consultá el saldo actualizado."
        if balances(entry)["pending"]:
            event = "PARTIAL"
            message = "Pago parcial validado. Consultá el importe pendiente en Pagos."
    announce(entry, f"{event}_{movement.pk}", message)
    if action == "approve" and not exceptional:
        confirm(entry)
        if entry.state == "CONFIRMED":
            Review.objects.create(
                entry=entry,
                actor=user,
                action="confirm",
                reason="Saldo cubierto por transferencia validada",
            )
