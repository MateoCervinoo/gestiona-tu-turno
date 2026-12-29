from zoneinfo import ZoneInfo

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.views import error
from apps.registrations.invitations import notify
from apps.registrations.models import Participant

from .models import Court, PublishedWindow, ScheduleExtension, Tournament
from .replacements import current_player
from .schedule_input import minute
from .schedule_resources import opened_windows
from .schedule_views import scoped
from .scheduling import Interval


class ExtensionInput(serializers.Serializer):
    court = serializers.IntegerField(min_value=1)
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    reason = serializers.CharField(max_length=500)
    key = serializers.UUIDField()


class ScheduleExtensions(APIView):
    @transaction.atomic
    def post(self, request, pk):
        tournament = scoped(request, pk)
        tournament = Tournament.objects.select_for_update().get(pk=tournament.pk)
        data = ExtensionInput(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        if not tournament.competitions.filter(draws__published=True).exists():
            raise ValidationError(
                "Usá la configuración del torneo antes de publicar su estructura competitiva."
            )
        existing = ScheduleExtension.objects.filter(key=values["key"]).first()
        if existing:
            if (
                existing.window.tournament_id,
                existing.window.court_id,
                existing.window.start,
                existing.window.end,
                existing.reason,
            ) == (
                pk,
                values["court"],
                values["start"],
                values["end"],
                values["reason"],
            ):
                return Response({"id": existing.pk})
            return error(409, "extension_key", "El comando ya está registrado.")
        court = get_object_or_404(
            Court.objects.select_for_update().select_related("club"),
            pk=values["court"],
            active=True,
            club__active=True,
        )
        start, end = values["start"], values["end"]
        if end <= start:
            raise ValidationError("El fin debe ser posterior al inicio.")
        period = Interval(minute(start), minute(end))
        if not any(
            span.contains(period)
            for span in opened_windows(
                court.club, start, end, ZoneInfo(tournament.timezone)
            )
        ):
            raise ValidationError(
                "La ampliación debe quedar dentro de la apertura de la sede."
            )
        if PublishedWindow.objects.filter(
            court=court, start__lt=end, end__gt=start
        ).exists():
            return error(
                409,
                "occupied_court",
                "La cancha ya está reservada durante ese intervalo.",
            )
        window = PublishedWindow.objects.create(
            tournament=tournament, court=court, start=start, end=end
        )
        change = ScheduleExtension.objects.create(
            window=window,
            actor=request.user,
            reason=values["reason"],
            key=values["key"],
        )
        seen = set()
        for member in Participant.objects.filter(
            entry__publication__tournament=tournament, entry__state="CONFIRMED"
        ):
            player = current_player(member)
            if player and player.pk not in seen:
                seen.add(player.pk)
                notify(
                    member,
                    f"schedule-window-{change.pk}-{player.pk}",
                    "Se amplió la disponibilidad de canchas de tu torneo. Podés revisar tus bloques.",
                    recipient=player,
                )
        return Response({"id": change.pk}, status=201)
