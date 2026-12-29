"""Medición reproducible sin umbrales deportivos ni garantías de rendimiento."""

from time import monotonic

import pytest

from apps.tournaments.models import Tournament
from apps.tournaments.schedule_generation import generate
from apps.tournaments.schedule_input import ScheduleInput
from apps.tournaments.schedule_views import rows, validate_slots
from apps.tournaments.views import snapshot


@pytest.mark.django_db(transaction=True)
def test_schedule_measurements(schedule_seed):
    for size in (8, 16, 24, 32):
        tournament = Tournament.objects.get(
            name=f"Programación de prueba · {size} parejas"
        )
        start = monotonic()
        windows = snapshot(tournament)["windows"]
        clubs = {w["club"] for w in windows}
        config = {
            "rules": [
                {
                    "competition": c.pk,
                    "phase": phase,
                    "duration": 30,
                    "rest": 10,
                    "preparation": 5,
                    "buffer": 0,
                    "windows": windows,
                }
                for c in tournament.competitions.all()
                for phase in ("group", "knockout")
            ],
            "travel": [
                {"origin": a, "destination": b, "minutes": 20}
                for a in clubs
                for b in clubs
                if a != b
            ],
            "blocks": [],
            "step": 30,
        }
        inputs = ScheduleInput(tournament, config)
        proposal, status, metrics = generate(inputs, {})
        selected, issues = validate_slots(inputs, rows(proposal.assignments, set()))
        assert selected and not issues
        print(
            f"F6 parejas={size} partidos={len(inputs.matches)} asignados={len(selected)} "
            f"estado={status} total={monotonic() - start:.3f}s métricas={metrics}"
        )
