from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.registrations.invitations import active_role

from .models import CompetitiveMatch, Court, ScheduleRevision
from .replacements import current_player


def official_rows(revision, player=None):
    slots = {row["match"]: row for row in revision.assignments}
    courts = Court.objects.select_related("club").in_bulk(
        {s["court"] for s in slots.values()}
    )
    matches = CompetitiveMatch.objects.filter(
        pk__in=slots, draw__competition__tournament=revision.tournament
    )
    rows = []
    for match in matches.select_related(
        "draw__competition__category", "draw__competition__division"
    ):
        slot = slots[match.pk]
        court = courts[slot["court"]]
        competition = match.draw.competition
        row = {
            "match": match.pk,
            "number": match.number,
            "competition": competition.pk,
            "category": competition.category.label,
            "division": competition.division.label,
            "court": court.pk,
            "court_name": court.name,
            "club": court.club_id,
            "club_name": court.club.name,
            "map_url": court.club.map_url,
            "start": slot["start"],
            "end": slot["end"],
            "state": match.state,
            "group": match.group,
            "round": match.round,
            "timezone": revision.tournament.timezone,
            "tournament": revision.tournament.name,
            "version": revision.version,
        }
        if player is not None:
            sides = []
            for index, entry in enumerate([match.left, match.right]):
                if match.started_at:
                    side = [
                        p.player
                        for p in match.participants.filter(side=index).select_related(
                            "player"
                        )
                    ]
                else:
                    side = (
                        [current_player(p) for p in entry.participants.all()]
                        if entry
                        else []
                    )
                sides.append([p for p in side if p])
            if not any(player in side for side in sides):
                continue
            row["pairs"] = [
                [f"{p.first_name} {p.last_name}" for p in pair] for pair in sides
            ]
        result = match.revisions.order_by("-version").first()
        row["sets"] = result.score.get("sets", []) if result else []
        rows.append(row)
    return sorted(rows, key=lambda row: (row["start"], row["court"]))


class OfficialSchedule(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        revision = (
            ScheduleRevision.objects.filter(tournament_id=pk, official=True)
            .order_by("-version")
            .first()
        )
        return Response(official_rows(revision) if revision else [])


class PersonalSchedule(APIView):
    def get(self, request):
        if active_role(request.user).get("role") != "player":
            raise PermissionDenied
        from django.db.models import Q

        player = request.user.player
        revisions = (
            ScheduleRevision.objects.filter(official=True)
            .filter(
                Q(tournament__publications__entry__participants__player=player)
                | Q(tournament__competitions__replacement__incoming=player)
            )
            .order_by("tournament_id", "-version")
            .distinct("tournament_id")
        )
        return Response(
            sorted(
                (row for r in revisions for row in official_rows(r, player)),
                key=lambda r: r["start"],
            )
        )
