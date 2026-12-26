from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.organizations.models import Organization

from . import payments
from .invitations import active_role
from .models import BankAccount, BankChange, Review, Transfer


class BankData(serializers.Serializer):
    holder = serializers.CharField(max_length=160)
    alias = serializers.CharField(max_length=80, allow_blank=True, default="")
    account_number = serializers.RegexField(
        r"^[0-9]{22}$", allow_blank=True, default=""
    )

    def validate(self, data):
        if not data["alias"] and not data["account_number"]:
            raise ValidationError("Ingresá alias o CBU/CVU.")
        return data


class Bank(APIView):
    def organization(self, user):
        role = active_role(user)
        if role.get("role") != "organizer" or not role.get("organization"):
            raise PermissionDenied()
        return role["organization"]

    def get(self, request):
        return JsonResponse(
            BankAccount.objects.filter(organization=self.organization(request.user))
            .values("holder", "alias", "account_number")
            .first(),
            safe=False,
        )

    @transaction.atomic
    def put(self, request):
        organization = self.organization(request.user)
        data = BankData(data=request.data)
        data.is_valid(raise_exception=True)
        Organization.objects.select_for_update().get(pk=organization)
        if BankAccount.objects.filter(
            organization_id=organization, **data.validated_data
        ).exists():
            return Response(data.data)
        account, _ = BankAccount.objects.update_or_create(
            organization_id=organization, defaults=data.validated_data
        )
        BankChange.objects.create(
            account=account,
            actor=request.user,
            reason="Configuración de instrucciones de transferencia",
        )
        return Response(data.data)


class Submission(serializers.Serializer):
    payer_id = serializers.IntegerField(required=False, min_value=1)
    submission_reason = serializers.CharField(required=False, max_length=500)
    amount = serializers.DecimalField(
        max_digits=22, decimal_places=2, min_value=Decimal("0.01")
    )
    key = serializers.UUIDField()
    reference = serializers.CharField(max_length=100)
    proof = serializers.FileField(write_only=True)

    def validate_reference(self, value):
        return value.strip().upper()


class Decision(serializers.Serializer):
    action = serializers.ChoiceField(choices=("approve", "reject", "refund"))
    reason = serializers.CharField(max_length=500, allow_blank=True, default="")
    amount = serializers.DecimalField(
        max_digits=22, decimal_places=2, min_value=Decimal("0.01"), required=False
    )
    key = serializers.UUIDField(required=False)


class Payments(APIView):
    def get(self, request):
        rows = payments.scope(request.user).select_related(
            "publication__tournament__scope", "agreed_publication"
        )
        result = []
        totals = defaultdict(lambda: defaultdict(Decimal))
        staff = active_role(request.user)["role"] in ("organizer", "admin")
        for entry in rows.order_by("-pk"):
            tournament = entry.publication.tournament
            bank = None
            can_report = payments.may_report(entry)
            if (
                can_report
                and entry.reserved_until
                and entry.reserved_until > timezone.now()
            ):
                bank = (
                    BankAccount.objects.filter(
                        organization=tournament.scope.organization_id
                    )
                    .values("holder", "account_number", "alias")
                    .first()
                )
            movements = list(
                entry.transfers.order_by("pk").values(
                    "id",
                    "amount",
                    "reference",
                    "status",
                    "reason",
                    "late",
                    "created_at",
                    "reviewed_at",
                    "reviewer_id",
                    "payer_id",
                    "submitted_by_id",
                    "submission_reason",
                )
            )
            for movement in movements:
                movement["amount"] = str(movement["amount"])
                movement["can_download"] = (
                    staff or movement["payer_id"] == request.user.pk
                )
            refunds = list(
                payments.Refund.objects.filter(transfer__entry=entry).values(
                    "id", "amount", "transfer_id", "actor_id", "reason", "created_at"
                )
            )
            for refund in refunds:
                refund["amount"] = str(refund["amount"])
            balances = payments.balances(entry)
            if staff:
                for field in ("reported", "validated", "refunded", "excess"):
                    totals[tournament.pk][field] += balances[field]
            result.append(
                dict(
                    id=entry.pk,
                    tournament=tournament.pk,
                    name=tournament.name,
                    competition=entry.competition,
                    state=entry.state,
                    economic_state=payments.payment_state(balances),
                    deadline=entry.reserved_until,
                    bank=bank,
                    can_report=can_report,
                    members=list(
                        entry.participants.exclude(player=None).values(
                            "player__user_id", "player__first_name"
                        )
                    )
                    if staff
                    else [],
                    timezone=entry.publication.snapshot["timezone"],
                    policy=payments.terms(entry)[2],
                    balances={k: format(v, ".2f") for k, v in balances.items()},
                    transfers=movements,
                    refunds=refunds,
                )
            )
        return Response(
            {
                "entries": result,
                "totals": {
                    k: {field: format(value, ".2f") for field, value in amounts.items()}
                    for k, amounts in totals.items()
                },
            },
            headers={"Cache-Control": "private, no-store"},
        )


class Upload(APIView):
    def post(self, request, pk):
        get_object_or_404(payments.scope(request.user).only("pk"), pk=pk)
        data = Submission(data=request.data)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        upload = values.pop("proof")
        if upload.size > 5 * 1024 * 1024:
            raise ValidationError("El comprobante supera 5 MiB.")
        raw = upload.read()
        mime = upload.content_type
        signatures = {
            "application/pdf": (b"%PDF-", b"%%EOF"),
            "image/png": (b"\x89PNG\r\n\x1a\n", b"IEND\xaeB`\x82"),
            "image/jpeg": (b"\xff\xd8\xff", b"\xff\xd9"),
        }
        if mime not in signatures:
            raise ValidationError("Adjuntá un PDF, PNG o JPEG válido.")
        header, trailer = signatures[mime]
        payload = raw.rstrip() if mime == "application/pdf" else raw
        if not payload.startswith(header) or not payload.endswith(trailer):
            raise ValidationError(
                "El contenido está incompleto o no coincide con el tipo de archivo."
            )
        movement = payments.submit(request.user, pk, values, raw, mime)
        return Response({"id": movement.pk})


class Verification(APIView):
    def post(self, request, pk, transfer):
        data = Decision(data=request.data)
        data.is_valid(raise_exception=True)
        payments.decide(request.user, pk, transfer, **data.validated_data)
        return Response(status=204)


class Proof(APIView):
    def get(self, request, pk, transfer):
        entry = get_object_or_404(payments.scope(request.user), pk=pk)
        rows = Transfer.objects.filter(entry=entry)
        if active_role(request.user).get("role") == "player":
            rows = rows.filter(payer=request.user)
        movement = get_object_or_404(rows, pk=transfer)
        return HttpResponse(
            bytes(movement.proof),
            content_type=movement.content_type,
            headers={
                "Content-Disposition": "attachment; filename=comprobante",
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )


class Confirmation(APIView):
    @transaction.atomic
    def post(self, request, pk):
        entry = payments.locked(request.user, pk)
        if entry.state != "CONFIRMED":
            exceptional = payments.balances(entry)["excess"] > 0
            reason = (
                serializers.CharField(max_length=500).run_validation(
                    request.data.get("reason")
                )
                if exceptional
                else "Saldo cubierto y reserva vigente"
            )
            if exceptional and active_role(request.user)["role"] not in (
                "organizer",
                "admin",
            ):
                raise PermissionDenied()
            payments.confirm(entry, accept_excess=exceptional)
            if entry.state != "CONFIRMED":
                raise ValidationError(
                    "Faltan condiciones para confirmar la inscripción."
                )
            Review.objects.create(
                entry=entry,
                actor=request.user,
                action="confirm",
                reason=reason,
            )
        return Response({"state": entry.state})
