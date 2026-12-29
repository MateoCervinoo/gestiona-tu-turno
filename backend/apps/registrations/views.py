from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Player

from .invitations import active_role, consent, consent_inbox, invite
from .models import Entry, Notice
from .proposals import propose, record_acceptance
from .review import competition_data, fiscal_scope, review
from .revisions import conditions, reconfirm


class InvitationData(serializers.Serializer):
    tournament = serializers.IntegerField(min_value=1)
    competition = serializers.IntegerField(min_value=1)
    partner_email = serializers.EmailField(required=False)
    partner = serializers.IntegerField(min_value=1, required=False)
    first_email = serializers.EmailField(required=False)

    def validate(self, attrs):
        if ("partner" in attrs) == ("partner_email" in attrs):
            raise serializers.ValidationError(
                "Elegí un jugador registrado o ingresá un correo."
            )
        return attrs


class Partners(APIView):
    def get(self, request):
        if active_role(request.user).get("role") not in ("player", "organizer"):
            raise PermissionDenied()
        term = request.query_params.get("q", "").strip()
        players = Player.objects.filter(user__verified_at__isnull=False)
        if not term:
            return Response([])
        players = players.filter(
            Q(first_name__icontains=term) | Q(last_name__icontains=term)
        ).order_by("last_name", "first_name", "pk")
        return Response(list(players.values("id", "first_name", "last_name")[:30]))


class ConsentData(serializers.Serializer):
    token = serializers.CharField(max_length=128)


def revision_offer(entry, user):
    consent = entry.participants.filter(email=user.email).first()
    if not consent:
        return None
    offer = (
        consent.revision_consents.filter(publication_id__gt=entry.publication_id)
        .select_related("publication")
        .order_by("-publication_id")
        .first()
    )
    if not offer:
        return None
    return {
        "publication": offer.publication_id,
        "accepted": bool(offer.accepted_at),
        "terms": conditions(offer.publication.snapshot, entry.competition),
    }


def economic_conditions(entry):
    publication = entry.agreed_publication or entry.publication
    row = next(
        c for c in publication.snapshot["competitions"] if c["id"] == entry.competition
    )
    return {
        "amount": row.get("effective_price"),
        "unit": publication.snapshot.get("unit"),
        "policy": publication.snapshot.get("policy"),
    }


class Entries(APIView):
    def get(self, request):
        role = active_role(request.user)
        entries = Entry.objects.select_related("publication", "agreed_publication")
        if role.get("role") == "player":
            entries = entries.filter(participants__email=request.user.email)
        elif role.get("role") == "admin":
            entries = entries.all()
        elif role.get("role") == "fiscal":
            entries = (
                entries.filter(fiscal_scope(request.user))
                .filter(
                    Q(cases__assigned=request.user)
                    | Q(cases__assigned=None, cases__status="REQUESTED")
                )
                .distinct()
                .exclude(participants__player__user=request.user)
            )
        elif role.get("role") == "organizer" and role.get("organization"):
            entries = entries.filter(
                publication__tournament__scope__organization_id=role["organization"]
            )
        else:
            raise PermissionDenied()
        return Response(
            [
                {
                    "id": e.pk,
                    "expires_at": e.expires_at,
                    "submitted_at": e.submitted_at,
                    "reserved_until": e.reserved_until,
                    "timezone": e.publication.snapshot["timezone"],
                    "tournament": e.publication.snapshot["name"],
                    "competition": e.competition,
                    "conditions": {
                        "division": competition_data(e)["division"].get("label", ""),
                        "category": competition_data(e)
                        .get("category", {})
                        .get("label", ""),
                        **economic_conditions(e),
                        "revision": e.publication.version,
                    },
                    "state": e.state,
                    "revision_offer": revision_offer(e, request.user)
                    if role.get("role") == "player"
                    else None,
                    "options": [
                        {
                            "id": c["id"],
                            "label": c["division"].get("label", "")
                            + " · "
                            + c.get("category", {}).get("label", ""),
                        }
                        for c in e.publication.snapshot["competitions"]
                        if c["id"] != e.competition
                    ],
                    "history": list(
                        e.reviews.order_by("pk").values(
                            "action", "reason", "created_at", "actor_id"
                        )
                    )
                    if role.get("role") != "player"
                    and not e.participants.filter(email=request.user.email).exists()
                    else [],
                    "proposal": hasattr(e, "proposal"),
                    "case": e.cases.order_by("-pk")
                    .values_list("status", flat=True)
                    .first(),
                    "members": [
                        {
                            "id": p.pk,
                            "name": p.player.first_name if p.player_id else "Invitado",
                            "consented": bool(p.consented_at),
                            "own": p.email == request.user.email,
                        }
                        for p in e.participants.all()
                    ],
                    "notices": list(
                        Notice.objects.filter(
                            Q(participant__email=request.user.email, recipient__isnull=True) | Q(recipient__user=request.user), participant__entry=e
                        )
                        .order_by("-pk")
                        .values_list("event", flat=True)
                    ),
                }
                for e in entries.order_by("-pk")
            ]
        )

    def post(self, request):
        data = InvitationData(data=request.data)
        data.is_valid(raise_exception=True)
        fields = dict(data.validated_data)
        tournament_id = fields.pop("tournament")
        if "partner" in fields:
            player = get_object_or_404(
                Player, pk=fields.pop("partner"), user__verified_at__isnull=False
            )
            fields["partner_email"] = player.user.email
        entry = invite(request.user, tournament_id=tournament_id, **fields)
        return Response({"id": entry.pk, "state": entry.state}, status=201)


class Consent(APIView):
    def post(self, request):
        data = ConsentData(data=request.data)
        data.is_valid(raise_exception=True)
        entry = consent(request.user, data.validated_data["token"])
        return Response({"id": entry.pk, "state": entry.state})


class InboxConsent(APIView):
    def post(self, request, pk, member):
        entry = consent_inbox(request.user, pk, member)
        return Response({"id": entry.pk, "state": entry.state})


class ReviewData(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=[
            "refer",
            "approve",
            "reject",
            "cancel",
            "age_exception",
            "multiple",
            "take",
            "provisional",
            "needs_info",
            "info",
            "appeal",
            "resolve_appeal",
            "reopen_review",
        ]
    )
    reason = serializers.CharField(max_length=2000, allow_blank=True, default="")


class ReviewEntry(APIView):
    def post(self, request, pk):
        data = ReviewData(data=request.data)
        data.is_valid(raise_exception=True)
        entry = review(request.user, pk, **data.validated_data)
        return Response({"id": entry.pk, "state": entry.state})


class AlternativeData(serializers.Serializer):
    competition = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=2000)


class Proposals(APIView):
    def post(self, request, pk):
        data = AlternativeData(data=request.data)
        data.is_valid(raise_exception=True)
        entry = propose(request.user, pk, **data.validated_data)
        return Response({"id": entry.pk, "state": entry.state}, status=201)


class RecordedAcceptance(APIView):
    def post(self, request, pk, member):
        entry = record_acceptance(request.user, pk, member)
        return Response({"id": entry.pk, "state": entry.state})


class Reconfirm(APIView):
    def post(self, request, pk, publication):
        entry = reconfirm(request.user, pk, publication)
        return Response({"id": entry.pk, "state": entry.state})
