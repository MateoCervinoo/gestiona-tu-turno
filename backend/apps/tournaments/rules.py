from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import error
from apps.organizations.views import require_admin

from .models import RuleRevision, SportRule


class DivisionParameters(serializers.Serializer):
    composition = serializers.ChoiceField(choices=["libre", "femenino", "mixta"])
    minimum_age = serializers.IntegerField(min_value=0, allow_null=True, default=None)
    maximum_age = serializers.IntegerField(min_value=0, allow_null=True, default=None)

    def validate(self, attrs):
        low, high = attrs["minimum_age"], attrs["maximum_age"]
        if low is not None and high is not None and low > high:
            raise serializers.ValidationError({"maximum_age": "Debe ser igual o mayor que la edad mínima."})
        return attrs


class FormatParameters(serializers.Serializer):
    sets_to_win = serializers.IntegerField(min_value=1)
    games_per_set = serializers.IntegerField(min_value=1)
    tiebreak_points = serializers.IntegerField(min_value=1, allow_null=True)
    deciding_supertiebreak_points = serializers.IntegerField(min_value=1, allow_null=True)


class RuleData(serializers.ModelSerializer):
    kind = serializers.CharField(source="rule.kind", read_only=True)

    class Meta:
        model = RuleRevision
        fields = ["id", "rule", "kind", "label", "active", "parameters"]
        read_only_fields = ["id", "rule"]


def current_rules():
    latest = SportRule.objects.annotate(latest=Max("revisions__id")).values("latest")
    return RuleRevision.objects.filter(pk__in=latest).select_related("rule").order_by("label", "pk")


class Rules(APIView):
    def get(self, request):
        require_admin(request.user)
        return Response(RuleData(current_rules(), many=True).data)

    @transaction.atomic
    def post(self, request, pk=None):
        require_admin(request.user)
        if pk is not None:
            rule = get_object_or_404(SportRule.objects.select_for_update(), pk=pk)
            if request.data.get("expected_version") != rule.revisions.latest("pk").pk:
                return error(409, "stale_version", "Otra persona guardó una versión más reciente. Recargá la página y revisá los cambios antes de guardar.")
        else:
            kind = serializers.ChoiceField(choices=["division", "format"]).run_validation(request.data.get("kind"))
            rule = SportRule.objects.create(kind=kind)
        data = RuleData(data=request.data)
        data.is_valid(raise_exception=True)
        schema = DivisionParameters if rule.kind == "division" else FormatParameters
        params = schema(data=data.validated_data["parameters"])
        params.is_valid(raise_exception=True)
        revision = data.save(rule=rule, actor=request.user, parameters=params.validated_data)
        return Response(RuleData(revision).data, status=201)
