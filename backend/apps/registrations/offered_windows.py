from apps.tournaments.models import ScheduleExtension


def extra_windows(tournament_id):
    rows = (
        ScheduleExtension.objects.filter(window__tournament_id=tournament_id)
        .select_related("window__court__club")
        .order_by("pk")
    )
    return [
        {
            "court": r.window.court_id,
            "club": r.window.court.club_id,
            "club_name": r.window.court.club.name,
            "court_name": r.window.court.name,
            "map_url": r.window.court.club.map_url,
            "start": r.window.start.isoformat(),
            "end": r.window.end.isoformat(),
        }
        for r in rows
    ]


def availability_windows(publication):

    # Agregar al final conserva los índices elegidos antes de la ampliación.
    return publication.snapshot["windows"] + extra_windows(publication.tournament_id)
