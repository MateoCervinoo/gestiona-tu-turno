from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.organizations.views import require_admin

from .models import Club, Court, Opening


def valid_zone(value):
    try:
        ZoneInfo(value)
    except (ValueError, ZoneInfoNotFoundError):
        raise serializers.ValidationError("Ingresá una zona horaria IANA válida.")
    return value


class CourtData(serializers.ModelSerializer):
    class Meta:
        model = Court
        fields = ["id", "name", "active"]


class OpeningData(serializers.ModelSerializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6, required=False, allow_null=True)

    class Meta:
        model = Opening
        fields = ["date", "weekday", "start", "end"]

    def validate(self, attrs):
        if (attrs.get("date") is None) == (attrs.get("weekday") is None):
            raise serializers.ValidationError("Indicá una fecha excepcional o un día semanal.")
        start, end = attrs.get("start"), attrs.get("end")
        if start is None and end is None and attrs.get("date"):
            return attrs
        if start is None or end is None:
            field = "start" if start is None else "end"
            raise serializers.ValidationError({field: "Completá la hora de apertura y la de cierre."})
        if start >= end:
            raise serializers.ValidationError({"end": "El cierre debe ser posterior a la apertura del mismo día."})
        return attrs


class ClubData(serializers.ModelSerializer):
    timezone = serializers.CharField(default="America/Argentina/Cordoba", max_length=80)
    courts = CourtData(many=True, read_only=True)
    openings = OpeningData(many=True, required=False, default=list)
    validate_timezone = staticmethod(valid_zone)

    class Meta:
        model = Club
        fields = ["id", "name", "map_url", "timezone", "active", "courts", "openings"]

    def validate_openings(self, windows):
        groups = {}
        for number, window in enumerate(windows, 1):
            group = groups.setdefault((window.get("weekday"), window.get("date")), [])
            for other_number, other in group:
                if not window.get("start") or not other.get("start") or (
                    window["start"] < other["end"] and other["start"] < window["end"]
                ):
                    raise serializers.ValidationError(f"Los horarios {other_number} y {number} se superponen. Revisá ambos intervalos.")
            group.append((number, window))
        return windows

    def save_club(self):
        windows = self.validated_data.pop("openings", None)
        club = self.save()
        if windows is not None:
            club.openings.all().delete()
            Opening.objects.bulk_create([Opening(club=club, **w) for w in windows])
        return club


class Clubs(APIView):
    def get(self, request):
        require_admin(request.user)
        return Response(ClubData(Club.objects.prefetch_related("courts", "openings").order_by("id"), many=True).data)

    @transaction.atomic
    def post(self, request, pk=None):
        require_admin(request.user)
        club = get_object_or_404(Club.objects.select_for_update(), pk=pk) if pk is not None else None
        data = ClubData(club, data=request.data, partial=club is not None)
        data.is_valid(raise_exception=True)
        return Response(ClubData(data.save_club()).data, status=200 if pk is not None else 201)


class Courts(APIView):
    @transaction.atomic
    def post(self, request, club_id, pk=None):
        require_admin(request.user)
        club = get_object_or_404(Club.objects.select_for_update(), pk=club_id)
        court = get_object_or_404(Court, club=club, pk=pk) if pk is not None else None
        data = CourtData(court, data=request.data, partial=court is not None)
        data.is_valid(raise_exception=True)
        if "name" in data.validated_data and club.courts.exclude(pk=pk).filter(name=data.validated_data["name"]).exists():
            raise serializers.ValidationError({"name": "Ya existe esa cancha en el club."})
        data.save(club=club)
        return Response(data.data, status=200 if pk is not None else 201)
