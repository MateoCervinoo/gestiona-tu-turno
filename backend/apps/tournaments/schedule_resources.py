from datetime import datetime
from zoneinfo import ZoneInfo

from .scheduling import Interval


def opened_windows(club, start, end, timezone):
    """Intersecta la oferta con la apertura vigente, incluidas excepciones y cierres."""
    zone = ZoneInfo(club.timezone)
    day = start.astimezone(zone).date()
    if (
        day != end.astimezone(zone).date()
        or start.astimezone(timezone).date() != end.astimezone(timezone).date()
    ):
        return []
    openings = list(club.openings.all())
    specific = [row for row in openings if row.date == day]
    applicable = specific or [
        row for row in openings if row.date is None and row.weekday == day.weekday()
    ]
    spans = []
    for row in applicable:
        if not row.start or not row.end:
            continue
        a = max(start, datetime.combine(day, row.start, zone))
        b = min(end, datetime.combine(day, row.end, zone))
        if a < b:
            # Redondear hacia dentro conserva las restricciones si la apertura tiene segundos.
            import math

            first, last = math.ceil(a.timestamp() / 60), math.floor(b.timestamp() / 60)
            if first < last:
                spans.append(Interval(first, last))
    return spans
