"""Traduce partidos y preferencias ya publicados a entradas del planificador."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from rest_framework.exceptions import ValidationError

from apps.registrations.models import Participant
from apps.registrations.offered_windows import availability_windows

from .models import CompetitiveMatch, ScheduleRevision
from .replacements import current_player
from .schedule_resources import opened_windows
from .schedule_solver import Candidate
from .scheduling import (
    Assignment,
    AvailabilityBlock,
    Interval,
    availability_at,
    window_conflicts,
)


def minute(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None or value.second or value.microsecond:
        raise ValidationError("Usá instantes con zona horaria y precisión de minutos.")
    return int(value.timestamp()) // 60


def instant(value):
    return datetime.fromtimestamp(value * 60, UTC).isoformat()


@dataclass
class PlayerAvailability:
    player: int
    blocks: list
    clubs: list


class ScheduleInput:
    def __init__(self, tournament, settings):
        self.settings = settings
        self.timezone = tournament.timezone
        self.courts = {}
        self.windows = {}
        for row in (
            tournament.published_windows.select_related("court__club", "extension")
            .prefetch_related("court__club__openings")
            .filter(court__active=True, court__club__active=True)
        ):
            self.courts[row.court_id] = row.court.club_id
            zone = ZoneInfo(tournament.timezone)
            if (
                hasattr(row, "extension")
                or row.start.astimezone(zone).date().isoformat() in tournament.dates
            ):
                self.windows.setdefault(row.court_id, []).extend(
                    opened_windows(row.court.club, row.start, row.end, zone)
                )
        self.matches = {
            m.pk: m
            for m in CompetitiveMatch.objects.filter(
                draw__published=True, draw__competition__tournament=tournament
            )
            .select_related("draw")
            .order_by("number", "pk")
        }
        group_origins = {}
        from .group_slots import validate_group_slots

        for draw in {m.draw for m in self.matches.values() if m.round}:
            if not hasattr(draw, "slot_plan"):
                continue
            groups = draw.structure["groups"]
            positions = [
                tuple(slot) if slot else None for slot in draw.slot_plan.positions
            ]
            ranked = sorted(slot for slot in positions if slot)
            rounds = validate_group_slots(
                groups, draw.structure["qualifying"], positions
            )
            offset = sum(
                m.draw_id == draw.pk and m.group is not None
                for m in self.matches.values()
            )
            for stage in rounds:
                for tie in stage:
                    for side, slot in (("left", tie.left), ("right", tie.right)):
                        if slot.origin == "entry":
                            group = ranked[slot.identifier - 1][0]
                            group_origins[draw.pk, offset + tie.identifier, side] = (
                                next(g for g in groups if g["number"] == group)
                            )
        self.dependencies = {}
        self.pairs = {}
        for mid, match in self.matches.items():
            pairs = set()
            predecessors = []
            for side in ("left", "right"):
                entry = getattr(match, side + "_id")
                source = getattr(match, side + "_source_id")
                group = group_origins.get((match.draw_id, match.number, side))
                if not group and match.round and entry and not source:
                    group = next(
                        (
                            g
                            for g in match.draw.structure.get("groups", [])
                            if entry in g["entries"]
                        ),
                        None,
                    )
                if group:
                    predecessors.extend(
                        m.pk
                        for m in self.matches.values()
                        if m.draw_id == match.draw_id and m.group == group["number"]
                    )
                if source:
                    predecessors.append(source)
                if entry:
                    pairs.add(entry)
                elif group:
                    pairs.update(group["entries"])
                elif source in self.pairs:
                    pairs.update(self.pairs[source])
                else:
                    raise ValidationError(
                        "Falta identificar los posibles participantes del cruce."
                    )
            self.dependencies[mid] = predecessors
            self.pairs[mid] = frozenset(pairs)
        offers = {}
        self.members = {}
        for member in Participant.objects.filter(
            entry_id__in=set().union(*self.pairs.values())
        ).select_related("player", "entry__publication"):
            player = current_player(member)
            if not player:
                raise ValidationError("Falta identificar un jugador de la pareja.")
            revision = member.availability.order_by("-pk").first()
            blocks = []
            if revision and player.pk == member.player_id:
                publication = member.entry.publication
                if publication.pk not in offers:
                    offers[publication.pk] = availability_windows(publication)
                offered = offers[publication.pk]
                for block in revision.blocks:
                    row = offered[block["index"]]
                    blocks.append(
                        AvailabilityBlock(
                            row["club"],
                            Interval(minute(row["start"]), minute(row["end"])),
                            block["status"],
                        )
                    )
            self.members.setdefault(member.entry_id, []).append(
                PlayerAvailability(
                    player.pk,
                    blocks,
                    revision.clubs
                    if revision and player.pk == member.player_id
                    else [],
                )
            )
        self.availability = {}
        for members in self.members.values():
            for member in members:
                combined = self.availability.setdefault(
                    member.player, PlayerAvailability(member.player, [], [])
                )
                combined.blocks.extend(member.blocks)
                combined.clubs.extend(member.clubs)
        self.rules = {(r["competition"], r["phase"]): r for r in settings["rules"]}
        self.travel = {
            (r["origin"], r["destination"]): r["minutes"] for r in settings["travel"]
        }

        previous = (
            tournament.schedules.filter(official=True).order_by("-version").first()
        )
        self.previous = (
            {r["match"]: r for r in previous.assignments} if previous else {}
        )
        self.fixed = {}
        self.actual = {}
        for row in previous.settings.get("resources", []) if previous else ():
            mid = row["match"]
            if mid in self.matches and self.matches[mid].state not in (
                "WAITING_PARTICIPANTS",
                "READY",
            ):
                assignment = Assignment(
                    mid,
                    row["court"],
                    row["club"],
                    Interval(row["start"], row["end"]),
                    frozenset(row["players"]),
                    frozenset(row["pairs"]),
                    row["rest"],
                    row["preparation"],
                    row["timezone"],
                )
                actual = self.actual_occupancy(self.matches[mid], assignment)
                if actual:
                    self.actual[mid] = actual
                self.fixed[mid] = Candidate(
                    assignment,
                    self.previous[mid]["unmarked"],
                    self.previous[mid]["missed"],
                )
        self.refresh_official(tournament)

    def actual_occupancy(self, match, assigned):
        from math import ceil, floor

        from django.utils import timezone

        if not match.started_at:
            return None
        start = floor(match.started_at.timestamp() / 60)
        if match.ended_at:
            end = ceil(match.ended_at.timestamp() / 60)
        else:
            end = max(
                ceil(timezone.now().timestamp() / 60),
                start + assigned.interval.end - assigned.interval.start,
            )
        return replace(
            assigned,
            interval=Interval(start, max(start + 1, end)),
            court=match.court_id or assigned.court,
            club=match.court.club_id if match.court_id else assigned.club,
        )

    def refresh_official(self, tournament):
        from .scheduling import resource_conflicts

        self.external = []
        self.external_conflicts = resource_conflicts
        players = {p.player for members in self.members.values() for p in members}
        revisions = (
            ScheduleRevision.objects.filter(official=True)
            .exclude(tournament=tournament)
            .order_by("tournament_id", "-version")
            .distinct("tournament_id")
        )
        for revision in revisions:
            resources = revision.settings.get("resources", [])
            games = CompetitiveMatch.objects.select_related("court").in_bulk(
                [r["match"] for r in resources]
            )
            pools = {pair for row in resources for pair in row["pairs"]}
            effective = {}
            for member in Participant.objects.filter(entry_id__in=pools).select_related(
                "player"
            ):
                player = current_player(member)
                if player:
                    effective.setdefault(member.entry_id, set()).add(player.pk)
            for row in resources:
                possible = set(row["players"]).union(
                    *(effective.get(pair, set()) for pair in row["pairs"])
                )
                if row["court"] in self.courts or players.intersection(possible):
                    self.external.append(
                        Assignment(
                            row["match"],
                            row["court"],
                            row["club"],
                            Interval(row["start"], row["end"]),
                            frozenset(possible),
                            frozenset(row["pairs"]),
                            row["rest"],
                            row["preparation"],
                            row["timezone"],
                        )
                    )

                    game = games.get(row["match"])
                    if game:
                        actual = self.actual_occupancy(game, self.external[-1])
                        if actual:
                            self.external.append(actual)

    def rule(self, mid):
        match = self.matches[mid]
        return self.rules.get(
            (match.draw.competition_id, "group" if match.group else "knockout")
        )

    def candidate(self, mid, court, start):
        if mid in self.fixed:
            fixed = self.fixed[mid]
            return (
                fixed
                if (fixed.assignment.court, fixed.assignment.interval.start)
                == (court, start)
                else None
            )
        rule = self.rule(mid)
        if not rule or court not in self.courts:
            return None
        members = [
            self.availability[pid]
            for pid in sorted(
                {
                    p.player
                    for pair in self.pairs[mid]
                    for p in self.members.get(pair, ())
                }
            )
        ]
        if any(len(self.members.get(pair, ())) != 2 for pair in self.pairs[mid]):
            return None
        interval = Interval(start, start + rule["duration"] + rule["buffer"])
        slot = Assignment(
            mid,
            court,
            self.courts[court],
            interval,
            frozenset(p.player for p in members),
            self.pairs[mid],
            rule["rest"],
            rule["preparation"],
            self.timezone,
        )
        if any(
            p in self.actual and self.actual[p].interval.end > start
            for p in self.dependencies[mid]
        ):
            return None
        if any(
            self.external_conflicts(slot, other, self.travel)
            for other in self.actual.values()
        ):
            return None
        if any(
            self.external_conflicts(slot, other, self.travel) for other in self.external
        ):
            return None
        allowed = [
            Interval(minute(w["start"]), minute(w["end"])) for w in rule["windows"]
        ]
        blocked = [
            Interval(minute(w["start"]), minute(w["end"]))
            for w in self.settings["blocks"]
            if w["court"] == court
        ]
        if window_conflicts(slot, self.windows[court], allowed, blocked, []):
            return None
        states = [availability_at(slot, p.blocks) for p in members]
        if "impossible" in states:
            return None
        missed = sum(
            1
            for p, state in zip(members, states, strict=True)
            if state != "preferred" and any(b.status == "preferred" for b in p.blocks)
        )
        missed += sum(1 for p in members if p.clubs and slot.club not in p.clubs)
        previous = self.previous.get(mid)
        moved = int(
            bool(
                previous
                and (minute(previous["start"]) != start or previous["court"] != court)
            )
        )
        return Candidate(slot, states.count("unmarked"), missed, moved)

    def changes_from_official(self, assignments):
        current = {row["match"]: row for row in assignments}
        changes = []
        for mid in sorted(current.keys() | self.previous.keys()):
            before = self.previous.get(mid, {})
            after = current.get(mid, {})
            fields = [
                key
                for key in ("start", "end", "court")
                if before.get(key) != after.get(key)
            ]
            if not fields:
                continue
            players = sorted(
                {
                    p.player
                    for pair in self.pairs.get(mid, ())
                    for p in self.members.get(pair, ())
                }
            )
            following = [
                game for game, parents in self.dependencies.items() if mid in parents
            ]
            changes.append(
                {
                    "match": mid,
                    "fields": fields,
                    "before": before,
                    "after": after,
                    "players": players,
                    "dependents": following,
                }
            )
        return changes

    def preference_report(self, assignments):
        report = {}
        for row in assignments:
            mid = row["match"]
            if mid not in self.matches or row["court"] not in self.courts:
                continue
            players = {
                p.player for pair in self.pairs[mid] for p in self.members.get(pair, ())
            }
            # Permite explicar incluso una asignación que quedó en conflicto tras un cambio.
            slot = Assignment(
                mid,
                row["court"],
                self.courts[row["court"]],
                Interval(minute(row["start"]), minute(row["end"])),
                frozenset(players),
                self.pairs[mid],
                0,
                0,
                self.timezone,
            )
            report[mid] = [
                {
                    "player": pid,
                    "time": availability_at(slot, self.availability[pid].blocks),
                    "venue": slot.club in self.availability[pid].clubs
                    if self.availability[pid].clubs
                    else None,
                }
                for pid in sorted(players)
            ]
        return report

    def basis(self):
        """Identificador de recursos, plantel y datos usados por la propuesta."""
        from dataclasses import asdict
        from hashlib import sha256
        from json import dumps

        state = {
            "windows": [
                (c, self.courts[c], sorted((w.start, w.end) for w in spans))
                for c, spans in sorted(self.windows.items())
            ],
            "actual": [
                (m, v.interval.start, v.interval.end, v.court)
                for m, v in sorted(self.actual.items())
            ],
            "external": [
                (
                    v.match,
                    v.interval.start,
                    v.interval.end,
                    v.court,
                    sorted(v.possible_players),
                )
                for v in self.external
            ],
            "matches": [
                (
                    mid,
                    m.version,
                    m.state,
                    sorted(self.pairs[mid]),
                    self.dependencies[mid],
                )
                for mid, m in self.matches.items()
            ],
            "members": [
                (pair, [asdict(p) for p in sorted(members, key=lambda p: p.player)])
                for pair, members in sorted(self.members.items())
            ],
        }
        return sha256(dumps(state, sort_keys=True).encode()).hexdigest()
