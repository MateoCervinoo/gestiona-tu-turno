from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.validators import UniqueTogetherValidator
from rest_framework.views import APIView

from apps.accounts.models import (
    CatalogRevision,
    CatalogValue,
    IdentityCorrection,
    Player,
)
from apps.accounts.players import adult

from .views import require_admin


class ValueData(serializers.ModelSerializer):
    class Meta:
        model = CatalogValue
        fields = ["id", "kind", "label", "position", "active"]
        validators = [UniqueTogetherValidator(
            queryset=CatalogValue.objects.all(), fields=("kind", "label"),
            message="Ya existe un valor con ese nombre en este catálogo. Elegí otro nombre.",
        )]


def archive(value, actor):
    CatalogRevision.objects.create(
        value=value, label=value.label, position=value.position, active=value.active, actor=actor
    )


class Catalog(APIView):
    def get(self, request):
        require_admin(request.user)
        return Response(ValueData(CatalogValue.objects.order_by("kind", "position", "pk"), many=True).data)

    @transaction.atomic
    def post(self, request):
        require_admin(request.user)
        data = ValueData(data=request.data)
        data.is_valid(raise_exception=True)
        archive(data.save(), request.user)
        return Response(data.data, status=201)


class Value(APIView):
    @transaction.atomic
    def patch(self, request, pk):
        require_admin(request.user)
        value = get_object_or_404(CatalogValue.objects.select_for_update(), pk=pk)
        if "kind" in request.data and value.kind != request.data["kind"]:
            raise serializers.ValidationError("El tipo es inmutable.")
        data = ValueData(value, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        archive(data.save(), request.user)
        return Response(data.data)

    @transaction.atomic
    def delete(self, request, pk):
        require_admin(request.user)
        value = get_object_or_404(CatalogValue.objects.select_for_update(), pk=pk)
        if not value.active:
            return Response(status=204)
        value.active = False
        value.save(update_fields=["active"])
        archive(value, request.user)
        return Response(status=204)


class CorrectionInput(serializers.Serializer):
    reason = serializers.CharField(max_length=500)
    birth_date = serializers.DateField(validators=[adult], required=False)
    gender = serializers.PrimaryKeyRelatedField(
        queryset=CatalogValue.objects.filter(kind="gender", active=True), required=False
    )

    def validate(self, attrs):
        if set(attrs) == {"reason"}:
            raise serializers.ValidationError("Seleccioná un dato para corregir.")
        return attrs


class Correction(APIView):
    @transaction.atomic
    def post(self, request, pk):
        require_admin(request.user)
        player = get_object_or_404(Player.objects.select_for_update(), pk=pk)
        data = CorrectionInput(data=request.data)
        data.is_valid(raise_exception=True)
        changes = dict(data.validated_data)
        reason = changes.pop("reason")
        for field, value in changes.items():
            setattr(player, field, value)
        player.save(update_fields=list(changes))
        IdentityCorrection.objects.create(
            player=player, actor=request.user, reason=reason,
            fields_changed=",".join(sorted(changes)),
        )
        return Response(status=204)
