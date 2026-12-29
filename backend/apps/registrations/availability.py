from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .invitations import active_role
from .models import Availability, AvailabilityRequest, Entry, Participant
from .offered_windows import availability_windows


class Block(serializers.Serializer):
    index = serializers.IntegerField(min_value=0)
    status = serializers.ChoiceField(choices=["available", "preferred", "impossible"])


class Preferences(serializers.Serializer):
    blocks = Block(many=True)
    clubs = serializers.ListField(child=serializers.IntegerField(min_value=1))


class ParticipantAvailability(APIView):
    def participant(self, request, pk, member):
        role = active_role(request.user)
        rows = Participant.objects.filter(entry_id=pk)
        if role.get("role") == "player":
            rows = rows.filter(email=request.user.email)
        elif role.get("role") == "organizer" and role.get("organization"):
            rows = rows.filter(
                entry__publication__tournament__scope__organization_id=role[
                    "organization"
                ]
            )
        else:
            raise PermissionDenied()
        return get_object_or_404(rows, pk=member)

    def get(self, request, pk, member):
        participant = self.participant(request, pk, member)
        snapshot = participant.entry.publication.snapshot
        latest = participant.availability.order_by("-pk").first()
        return Response(
            {
                "locked": bool(participant.entry.availability_locked_at),
                "windows": availability_windows(participant.entry.publication),
                "timezone": snapshot["timezone"],
                "requests": list(
                    participant.availabilityrequest_set.filter(status="PENDING").values(
                        "id", "blocks", "clubs"
                    )
                ),
                "blocks": latest.blocks if latest else [],
                "clubs": latest.clubs if latest else [],
            }
        )

    @transaction.atomic
    def post(self, request, pk, member):
        participant = self.participant(request, pk, member)
        entry = Entry.objects.select_for_update().get(pk=pk)
        if entry.state in ("CANCELLED", "REJECTED"):
            raise ValidationError("La inscripción ya no está activa.")
        if request.data.get("decision") in ("approve", "reject"):
            if active_role(request.user).get("role") != "organizer":
                raise PermissionDenied()
            request_id = serializers.IntegerField(min_value=1).run_validation(
                request.data.get("request_id")
            )
            change = get_object_or_404(
                AvailabilityRequest,
                participant=participant,
                pk=request_id,
                status="PENDING",
            )
            change.status = request.data["decision"].upper()
            change.reviewer = request.user
            change.reviewed_at = timezone.now()
            change.save()
            if change.status == "APPROVE":
                Availability.objects.create(
                    participant=participant,
                    actor=request.user,
                    blocks=change.blocks,
                    clubs=change.clubs,
                )
            return Response(status=204)
        if (
            entry.availability_locked_at
            and active_role(request.user).get("role") == "player"
            and request.data.get("request_change") is not True
        ):
            raise PermissionDenied("El organizador debe gestionar este cambio.")
        data = Preferences(data=request.data)
        data.is_valid(raise_exception=True)
        blocks, clubs = data.validated_data["blocks"], data.validated_data["clubs"]
        windows = availability_windows(entry.publication)
        indices = [b["index"] for b in blocks]
        if len(set(indices)) != len(indices) or any(i >= len(windows) for i in indices):
            raise ValidationError("Elegí bloques publicados sin repetir.")
        if not set(clubs) <= {w["club"] for w in windows} or len(set(clubs)) != len(
            clubs
        ):
            raise ValidationError("Elegí sedes publicadas sin repetir.")
        if request.data.get("request_change") is True:
            AvailabilityRequest.objects.create(
                participant=participant, actor=request.user, blocks=blocks, clubs=clubs
            )
        else:
            Availability.objects.create(
                participant=participant, actor=request.user, blocks=blocks, clubs=clubs
            )
        return Response(status=204)
