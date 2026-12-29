from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Player
from apps.organizations.models import Grant
from apps.registrations.invitations import active_role
from apps.registrations.models import Entry, Participant
from apps.registrations.review import check_players, fiscal_scope

from .models import Competition, CompetitiveMatch, Replacement
from .preparation import GroupPreview


def current_player(member):
    latest = (
        member.replacements.exclude(applied_at=None)
        .order_by("-applied_at", "-pk")
        .first()
    )
    return latest.incoming if latest else member.player


def can_change(comp, entry):
    if entry.state != "CONFIRMED":
        raise serializers.ValidationError("La inscripción ya no está confirmada.")
    matches = CompetitiveMatch.objects.filter(draw__competition=comp)
    own = matches.filter(Q(left=entry) | Q(right=entry))
    if (
        hasattr(comp, "finish")
        or own.filter(state__in=["IN_PROGRESS", "SUSPENDED"]).exists()
    ):
        raise serializers.ValidationError(
            "El cambio solo puede aplicarse entre partidos."
        )
    if (
        matches.exclude(state__in=["READY", "WAITING_PARTICIPANTS"]).exists()
        and not own.filter(state="READY").exists()
    ):
        raise serializers.ValidationError("La pareja debe tener un partido pendiente.")


class ProposeReplacement(GroupPreview):
    http_method_names = ["post"]

    @transaction.atomic
    def post(self, request, pk):
        comp = self.competition(request, pk)
        Competition.objects.select_for_update().get(pk=pk)
        key = serializers.UUIDField().run_validation(request.data.get("key"))
        duplicate = Replacement.objects.filter(competition=comp, key=key).first()
        if duplicate:
            return Response({"id": duplicate.pk})
        reason = serializers.CharField(max_length=500).run_validation(
            request.data.get("reason")
        )
        members = Participant.objects.filter(
            entry__competition=pk,
            entry__publication__tournament=comp.tournament,
            entry__state="CONFIRMED",
        )
        member = get_object_or_404(members, pk=request.data.get("member"))
        can_change(comp, member.entry)
        matches = CompetitiveMatch.objects.filter(draw__competition=comp)
        if (
            matches.exclude(state__in=["READY", "WAITING_PARTICIPANTS"]).exists()
            and request.data.get("injury") is not True
        ):
            raise serializers.ValidationError(
                "Durante la competencia el cambio requiere lesión."
            )
        incoming = get_object_or_404(
            Player, pk=request.data.get("incoming"), user__verified_at__isnull=False
        )
        partner = current_player(member.entry.participants.exclude(pk=member.pk).get())
        outgoing = current_player(member)
        if incoming.pk in (partner.pk, outgoing.pk):
            raise serializers.ValidationError("El sustituto debe ser otro jugador.")
        if member.replacements.filter(applied_at=None).exists():
            raise serializers.ValidationError(
                "Ya hay una propuesta pendiente para este integrante."
            )
        pair_grants = Grant.objects.filter(
            user_id__in=[incoming.user_id, partner.user_id], revoked_at=None
        )
        required = pair_grants.filter(
            kind="organizer",
            user_id__in=pair_grants.filter(
                kind="membership", organization=comp.tournament.scope.organization
            ).values("user_id"),
        ).exists()
        change = Replacement.objects.create(
            competition=comp,
            member=member,
            outgoing=outgoing,
            incoming=incoming,
            partner=partner,
            actor=request.user,
            reason=reason,
            key=key,
            fiscal_required=required or request.data.get("refer_fiscal") is True,
        )
        return Response({"id": change.pk}, status=201)


class ReplacementConsent(APIView):
    @transaction.atomic
    def post(self, request, pk):
        change = get_object_or_404(Replacement, pk=pk)
        Competition.objects.select_for_update().get(pk=change.competition_id)
        change.refresh_from_db()
        Player.objects.select_for_update().get(pk=change.incoming_id)
        role = active_role(request.user).get("role")
        if role == "player" and request.user.pk in (
            change.partner.user_id,
            change.incoming.user_id,
        ):
            field = (
                "partner_consent"
                if request.user.pk == change.partner.user_id
                else "incoming_consent"
            )
            if not getattr(change, field):
                setattr(change, field, timezone.now())
                change.save(update_fields=[field])
        elif (
            role == "fiscal"
            and change.fiscal_required
            and request.user.pk
            not in (
                change.partner.user_id,
                change.incoming.user_id,
                change.outgoing.user_id,
            )
            and Entry.objects.filter(
                fiscal_scope(request.user), pk=change.member.entry_id
            ).exists()
        ):
            if not change.fiscal_id:
                change.fiscal = request.user
                change.save(update_fields=["fiscal"])
        else:
            raise PermissionDenied
        if (
            not change.applied_at
            and change.partner_consent
            and change.incoming_consent
            and (not change.fiscal_required or change.fiscal_id)
        ):
            comp, entry = change.competition, change.member.entry
            can_change(comp, entry)
            partner = current_player(
                entry.participants.exclude(pk=change.member_id).get()
            )
            if (
                partner != change.partner
                or current_player(change.member) != change.outgoing
            ):
                raise serializers.ValidationError(
                    "Los integrantes cambiaron durante la propuesta."
                )
            other_entries = Entry.objects.filter(publication__tournament=comp.tournament,
                state__in=["CONFIRMED","RESERVED","WAITLISTED"]).exclude(competition=comp.pk)
            from apps.registrations.review import compatible_windows

            for other in other_entries.prefetch_related("participants"):
                if not any(current_player(m) == change.incoming for m in other.participants.all()):
                    continue
                if not entry.reviews.filter(action="multiple").exists() or not all(
                    compatible_windows(candidate) for candidate in (entry, other)
                ):
                    raise serializers.ValidationError("Revisá la autorización múltiple y la disponibilidad.")
            if check_players(entry, [partner, change.incoming]):
                raise serializers.ValidationError(
                    "El cambio requiere una nueva excepción de edad."
                )
            for member in Participant.objects.filter(
                entry__competition=comp.pk, entry__state="CONFIRMED"
            ).exclude(entry=entry):
                if current_player(member) != change.incoming:
                    continue
                previous = CompetitiveMatch.objects.filter(
                    draw__competition=comp
                ).filter(Q(left=member.entry) | Q(right=member.entry))
                eliminated = (
                    previous.filter(
                        round__isnull=False,
                        state__in=["FINISHED", "WALKOVER", "RETIRED"],
                    )
                    .exclude(winner=member.entry)
                    .exists()
                )
                if not eliminated:
                    from .elimination import group_table

                    draw = comp.draws.filter(published=True).first()
                    group = (
                        next(
                            (
                                g
                                for g in draw.structure.get("groups", [])
                                if member.entry_id in g["entries"]
                            ),
                            None,
                        )
                        if draw
                        else None
                    )
                    if group:
                        table, complete = group_table(draw, group)
                        place = next(
                            r.position for r in table if r.entry == member.entry_id
                        )
                        eliminated = (
                            complete
                            and place is not None
                            and place > draw.structure["qualifying"]
                        )
                if not eliminated:
                    raise serializers.ValidationError(
                        "El sustituto ya integra otra pareja activa."
                    )
            change.applied_at = timezone.now()
            change.save(update_fields=["applied_at"])
            from .schedule_notices import announce_match

            upcoming = CompetitiveMatch.objects.filter(draw__competition=change.competition,
                state__in=["READY", "WAITING_PARTICIPANTS"]).filter(
                    Q(left_id=change.member.entry_id) | Q(right_id=change.member.entry_id))
            for match in upcoming:
                announce_match(match, f"replacement-{change.pk}", [(change.member, change.outgoing)])
        return Response({"applied": bool(change.applied_at)})


class ReplacementInbox(APIView):
    def get(self, request):
        role = active_role(request.user)
        rows = Replacement.objects.filter(applied_at=None)
        if role.get("role") == "player":
            rows = rows.filter(
                Q(partner__user=request.user, partner_consent=None)
                | Q(incoming__user=request.user, incoming_consent=None)
            )
        elif role.get("role") == "fiscal":
            rows = rows.filter(
                member__entry__in=Entry.objects.filter(fiscal_scope(request.user)),
                fiscal_required=True,
                fiscal=None,
            ).exclude(
                Q(partner__user=request.user)
                | Q(incoming__user=request.user)
                | Q(outgoing__user=request.user)
            )
        else:
            raise PermissionDenied
        return Response(
            [
                {
                    "id": r.pk,
                    "tournament": r.competition.tournament.name,
                    "outgoing": str(r.outgoing.first_name) + " " + r.outgoing.last_name,
                    "incoming": r.incoming.first_name + " " + r.incoming.last_name,
                    "partner": r.partner.first_name + " " + r.partner.last_name,
                }
                for r in rows.select_related(
                    "competition__tournament", "outgoing", "incoming", "partner"
                )
            ]
        )
