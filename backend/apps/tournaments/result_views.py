from dataclasses import asdict

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Player

from .elimination import group_table
from .models import Competition, MatchParticipant, Tournament


class TournamentResults(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def get(self, request, pk):
        tournament = get_object_or_404(Tournament.objects.exclude(state="DRAFT"), pk=pk)
        competitions = []
        for comp in (
            Competition.objects.select_for_update()
            .filter(tournament=tournament)
            .order_by("pk")
        ):
            draw = comp.draws.filter(published=True).first()
            if not draw:
                continue
            matches = []
            for match in (
                draw.matches.select_related("left_source", "right_source")
                .prefetch_related("revisions", "participants__player")
                .order_by("number")
            ):
                last = max(match.revisions.all(), key=lambda r: r.version, default=None)
                score = last.score if last else {}
                matches.append(
                    {
                        "number": match.number,
                        "version": match.version,
                        "group": match.group,
                        "round": match.round,
                        "left": match.left_id,
                        "right": match.right_id,
                        "state": match.state,
                        "winner": match.winner_id,
                        "sets": score.get("sets", []),
                        "award": score.get("award"),
                        "left_source": match.left_source.number
                        if match.left_source_id
                        else None,
                        "right_source": match.right_source.number
                        if match.right_source_id
                        else None,
                        "names": [
                            [
                                p.player.first_name + " " + p.player.last_name
                                for p in match.participants.all()
                                if p.side == side
                            ]
                            for side in (0, 1)
                        ]
                        if request.user
                        else None,
                        "tiebreaks": score.get("tiebreaks", {}),
                        "unfinished": score.get("unfinished"),
                    }
                )
            groups = []
            for group in draw.structure.get("groups", []):
                rows, complete = group_table(draw, group)
                groups.append(
                    {
                        "number": group["number"],
                        "complete": complete,
                        "table": [
                            {
                                **asdict(row),
                                "played": row.played,
                                "set_diff": row.difference[0],
                                "qualified": bool(
                                    row.position <= draw.structure["qualifying"]
                                )
                                if complete and row.position
                                else None,
                                "game_diff": row.difference[1],
                            }
                            for row in rows
                        ],
                    }
                )
            competitions.append(
                {
                    "id": comp.pk,
                    "champion": comp.finish.champion_id
                    if hasattr(comp, "finish")
                    else None,
                    "runner_up": comp.finish.runner_up_id
                    if hasattr(comp, "finish")
                    else None,
                    "groups": groups,
                    "matches": matches,
                }
            )
        return Response(
            {"tournament": pk, "state": tournament.state, "competitions": competitions}
        )


class PlayerHistory(APIView):
    def get(self, request, pk):
        player = get_object_or_404(Player, pk=pk, user__verified_at__isnull=False)
        rows = (
            MatchParticipant.objects.filter(
                player=player,
                match__state__in=["FINISHED", "RETIRED"],
                match__draw__published=True,
            )
            .select_related(
                "match__draw__competition__tournament",
                "match__draw__competition__category",
            )
            .prefetch_related("match__participants__player", "match__revisions")
        )
        history = []
        for row in rows.order_by("-match__started_at", "-pk"):
            match = row.match
            competition = match.draw.competition
            members = list(match.participants.all())
            history.append(
                {
                    "tournament": competition.tournament.name,
                    "competition": competition.pk,
                    "category": competition.category.label,
                    "round": match.round,
                    "group": match.group,
                    "started_at": match.started_at,
                    "state": match.state,
                    "substitution": row.member.player_id != player.pk,
                    "title": (
                        "Campeón"
                        if match.winner_id == (match.left_id, match.right_id)[row.side]
                        else "Subcampeón"
                    )
                    if hasattr(competition, "finish")
                    and match.round
                    and not match.left_descendants.exists()
                    and not match.right_descendants.exists()
                    else None,
                    "won": match.winner_id == (match.left_id, match.right_id)[row.side],
                    "sets": max(
                        match.revisions.all(), key=lambda r: r.version
                    ).score.get("sets", []),
                    "partner": [
                        m.player.first_name + " " + m.player.last_name
                        for m in members
                        if m.side == row.side and m.player_id != pk
                    ],
                    "opponents": [
                        m.player.first_name + " " + m.player.last_name
                        for m in members
                        if m.side != row.side
                    ],
                }
            )
        return Response(history)


class MyCompetitions(APIView):
    def get(self, request):
        from rest_framework.exceptions import PermissionDenied

        from apps.registrations.invitations import active_role
        from apps.registrations.models import Entry

        if active_role(request.user).get("role") != "player":
            raise PermissionDenied
        entries = Entry.objects.filter(
            state="CONFIRMED", participants__player__user=request.user
        )
        actual = MatchParticipant.objects.filter(player__user=request.user)
        from .models import Replacement

        extra = Replacement.objects.filter(
            incoming__user=request.user, applied_at__isnull=False
        )
        ids = set(entries.values_list("competition", flat=True)) | set(
            actual.values_list("match__draw__competition", flat=True)
        )
        ids.update(extra.values_list("competition", flat=True))
        player = get_object_or_404(Player, user=request.user)
        return Response(
            {
                "player": player.pk,
                "competitions": [
                    {
                        "id": c.pk,
                        "tournament": c.tournament_id,
                        "name": c.tournament.name,
                        "category": c.category.label,
                        "entries": list(
                            entries.filter(competition=c.pk).values_list(
                                "pk", flat=True
                            )
                        )
                        + list(
                            extra.filter(competition=c).values_list(
                                "member__entry", flat=True
                            )
                        ),
                    }
                    for c in Competition.objects.filter(pk__in=ids).select_related(
                        "tournament", "category"
                    )
                ],
            }
        )
