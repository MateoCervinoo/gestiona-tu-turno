from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import CatalogValue, Player

from .invitations import active_role
from .models import Entry, Participant, SportingRecord
from .review import fiscal_scope


class RecordData(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["note", "category"])
    category = serializers.PrimaryKeyRelatedField(
        queryset=CatalogValue.objects.filter(kind="category", active=True),
        required=False,
    )
    tag = serializers.CharField(max_length=80, required=False)
    text = serializers.CharField(max_length=2000)
    reason = serializers.CharField(max_length=1000)
    previous = serializers.IntegerField(min_value=1, required=False)


class Records(APIView):
    def member(self, user, pk, member):
        role = active_role(user)
        entries = Entry.objects.exclude(state__in=["WAITING_PARTNER", "CANCELLED"])
        if role.get("role") == "organizer" and role.get("organization"):
            entries = entries.filter(
                publication__tournament__scope__organization_id=role["organization"]
            )
        elif role.get("role") == "fiscal":
            entries = (
                entries.filter(fiscal_scope(user))
                .filter(
                    Q(cases__assigned=user)
                    | Q(cases__status="REQUESTED", cases__assigned=None)
                )
                .distinct()
                .exclude(participants__player__user=user)
            )
        elif role.get("role") != "admin":
            raise PermissionDenied()
        return get_object_or_404(
            Participant.objects.exclude(player__user=user),
            pk=member,
            entry_id=pk,
            entry__in=entries,
            player__isnull=False,
        )

    def get(self, request, pk, member):
        participant = self.member(request.user, pk, member)
        records = SportingRecord.objects.filter(
            participant__player=participant.player
        ).order_by("-pk")
        return Response(
            {
                "declared": participant.player.category_id,
                "records": list(
                    records.values(
                        "id",
                        "kind",
                        "category_id",
                        "category__label",
                        "text",
                        "tag",
                        "reason",
                        "actor_id",
                        "previous_id",
                        "created_at",
                    )
                ),
            }
        )

    @transaction.atomic
    def post(self, request, pk, member):
        participant = self.member(request.user, pk, member)
        Entry.objects.select_for_update().get(pk=pk)
        Player.objects.select_for_update().get(pk=participant.player_id)
        data = RecordData(data=request.data)
        data.is_valid(raise_exception=True)
        fields = dict(data.validated_data)
        role = active_role(request.user)["role"]
        if (
            role == "fiscal"
            and not participant.entry.cases.filter(
                resolved_at=None, assigned=request.user
            ).exists()
        ):
            raise PermissionDenied("Se requiere un caso abierto tomado por el fiscal.")
        previous_id = fields.pop("previous", None)
        records = SportingRecord.objects.filter(
            participant__player_id=participant.player_id, kind=fields["kind"]
        )
        if fields["kind"] == "category":
            if role not in ("admin", "fiscal") or not fields.get("category"):
                raise PermissionDenied()
            previous = records.order_by("-pk").first()
            if role == "admin" and previous is None:
                raise PermissionDenied(
                    "La revisión administrativa requiere una decisión fiscal anterior."
                )
        else:
            if "category" in fields:
                raise ValidationError(
                    "La categoría se registra en una decisión separada."
                )
            previous = None
            if previous_id:
                previous = get_object_or_404(
                    records, pk=previous_id, replacement__isnull=True
                )
                if role != "admin" and previous.actor_id != request.user.pk:
                    raise PermissionDenied()
        record = SportingRecord.objects.create(
            participant=participant, actor=request.user, previous=previous, **fields
        )
        return Response({"id": record.pk}, status=201)
