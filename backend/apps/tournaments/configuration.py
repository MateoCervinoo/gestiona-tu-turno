from zoneinfo import ZoneInfo

from rest_framework import serializers

from apps.accounts.models import CatalogValue

from .models import Competition, Court, CourtWindow, PublishedWindow, Tournament
from .rules import current_rules
from .venues import valid_zone


class General(serializers.ModelSerializer):
    dates = serializers.ListField(child=serializers.DateField(), allow_empty=False)
    currency = serializers.ChoiceField(choices=["ARS"])
    invitation_hours = serializers.IntegerField(min_value=1, max_value=2147483647, default=48)
    payment_hours = serializers.IntegerField(min_value=1, max_value=2147483647, default=24)
    price_minor = serializers.IntegerField(min_value=0, max_value=2**63 - 1)
    validate_timezone = staticmethod(valid_zone)

    class Meta:
        model = Tournament
        fields = ["name", "timezone", "dates", "price_minor", "currency", "unit", "policy", "closes_at", "invitation_hours", "payment_hours"]

    def validate_dates(self, dates):
        return sorted({date.isoformat() for date in dates})


class Selection(serializers.Serializer):
    division = serializers.PrimaryKeyRelatedField(queryset=current_rules().filter(rule__kind="division", active=True))
    category = serializers.PrimaryKeyRelatedField(queryset=CatalogValue.objects.filter(kind="category", active=True))
    format = serializers.PrimaryKeyRelatedField(queryset=current_rules().filter(rule__kind="format", active=True))
    capacity = serializers.IntegerField(min_value=1, max_value=2147483647)
    price_override = serializers.IntegerField(min_value=0, max_value=2**63 - 1, default=None, allow_null=True)


class Window(serializers.Serializer):
    court = serializers.PrimaryKeyRelatedField(queryset=Court.objects.filter(active=True, club__active=True))
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()


def check_windows(tournament, windows):
    intervals = {}
    for number, window in enumerate(windows, 1):
        court, start, end = window["court"], window["start"], window["end"]
        zone = ZoneInfo(tournament.timezone)
        if start >= end or any(v.astimezone(zone).date().isoformat() not in tournament.dates for v in (start, end)):
            raise serializers.ValidationError({"windows": f"Franja {number}: el fin debe ser posterior al inicio y ambas fechas deben pertenecer al torneo."})
        local_start, local_end = [v.astimezone(ZoneInfo(court.club.timezone)) for v in (start, end)]
        day = local_start.date()
        openings = court.club.openings.filter(date=day)
        if not openings.exists():
            openings = court.club.openings.filter(weekday=day.weekday())
        if day != local_end.date() or not openings.filter(start__lte=local_start.time(), end__gte=local_end.time()).exists():
            raise serializers.ValidationError({"windows": f"Franja {number}: elegí un intervalo dentro del horario de apertura del club."})
        spans = intervals.setdefault(court.pk, [])
        other_tournaments = PublishedWindow.objects.filter(court=court, start__lt=end, end__gt=start).exclude(tournament=tournament)
        if any(start < b and a < end for a, b in spans) or other_tournaments.exists():
            raise serializers.ValidationError({"windows": f"Franja {number}: la cancha ya tiene otra franja en ese horario."})
        spans.append((start, end))


def configure(tournament, payload):
    windows = Window(data=payload.get("windows"), many=True)
    if not windows.is_valid():
        raise serializers.ValidationError({"windows": windows.errors})
    choices = Selection(data=payload.get("competitions"), many=True)
    if not choices.is_valid():
        raise serializers.ValidationError({"competitions": choices.errors})
    check_windows(tournament, windows.validated_data)
    keys = [(c["division"].pk, c["category"].pk) for c in choices.validated_data]
    if len(keys) != len(set(keys)):
        raise serializers.ValidationError({"competitions": "Hay competencias duplicadas."})
    tournament.windows.all().delete()
    CourtWindow.objects.bulk_create([CourtWindow(tournament=tournament, **w) for w in windows.validated_data])
    retained = []
    for row in choices.validated_data:
        division, category = row["division"], row["category"]
        competition, _ = Competition.objects.update_or_create(
            tournament=tournament, division=division, category=category,
            defaults={k: row[k] for k in ("format", "price_override", "capacity")},
        )
        retained.append(competition.pk)
    tournament.competitions.exclude(pk__in=retained).delete()
