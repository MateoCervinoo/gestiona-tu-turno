"""Reglas de intervalos para el cronograma. Los tiempos son minutos UTC absolutos."""

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class Interval:
    start: int
    end: int

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError("La franja debe tener duración positiva.")

    def overlaps(self, other):
        return self.start < other.end and other.start < self.end

    def contains(self, other):
        return self.start <= other.start and other.end <= self.end


@dataclass(frozen=True)
class Assignment:
    match: int
    court: int
    club: int
    interval: Interval
    possible_players: frozenset[int]
    possible_pairs: frozenset[int]
    rest: int
    preparation: int
    timezone: str

    def __post_init__(self):
        if min(self.rest, self.preparation) < 0:
            raise ValueError("Los márgenes deben ser no negativos.")


def resource_conflicts(first, second, travel):
    """Compara incluso asignaciones de competencias y torneos diferentes."""
    earlier, later = sorted((first, second), key=lambda item: item.interval.start)
    gap = later.interval.start - earlier.interval.end
    issues = []
    if earlier.court == later.court and gap < earlier.preparation:
        issues.append("court")
    shared = (
        earlier.possible_players & later.possible_players
        or earlier.possible_pairs & later.possible_pairs
    )
    if shared:
        if earlier.club != later.club:
            for zone in {earlier.timezone, later.timezone}:
                tz = ZoneInfo(zone)
                last_day = datetime.fromtimestamp(
                    (earlier.interval.end * 60) - 1, tz
                ).date()
                next_day = datetime.fromtimestamp(later.interval.start * 60, tz).date()
                if next_day <= last_day:
                    issues.append("same_day_club")
                    return issues
        transfer = (
            0 if earlier.club == later.club else travel.get((earlier.club, later.club))
        )
        if transfer is None:
            issues.append("missing_travel")
        elif transfer < 0:
            raise ValueError("El traslado debe ser no negativo.")
        elif gap < max(earlier.rest, later.rest) + transfer:
            issues.append("participant")
    return issues


def window_conflicts(assignment, court_windows, phase_windows, blocked, impossible):
    period = assignment.interval
    issues = []
    if not any(window.contains(period) for window in court_windows):
        issues.append("court_window")
    if not any(window.contains(period) for window in phase_windows):
        issues.append("phase_window")
    if any(window.overlaps(period) for window in blocked):
        issues.append("blocked")
    if any(window.overlaps(period) for window in impossible):
        issues.append("unavailable")
    return issues


@dataclass(frozen=True)
class AvailabilityBlock:
    club: int
    interval: Interval
    status: str


def availability_at(assignment, blocks):
    """Imposibilidad por sede ante cualquier solape; aceptación por cobertura."""
    same_club = [block for block in blocks if block.club == assignment.club]
    if any(
        block.status == "impossible" and block.interval.overlaps(assignment.interval)
        for block in same_club
    ):
        return "impossible"
    for status in ("preferred", "available"):
        cursor = assignment.interval.start
        for block in sorted(same_club, key=lambda item: item.interval.start):
            if block.status == "impossible" or (
                status == "preferred" and block.status != status
            ):
                continue
            if block.interval.start <= cursor < block.interval.end:
                cursor = block.interval.end
            if cursor >= assignment.interval.end:
                return status
    return "unmarked"
