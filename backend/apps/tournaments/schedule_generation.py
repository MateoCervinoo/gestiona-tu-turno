"""Enumera candidatos y limita el costo total antes de invocar CP-SAT."""

from collections import deque
from time import monotonic

from .schedule_solver import solve


def generate(inputs, locks, seconds=3, competitions=None):
    started = monotonic()
    options = {}
    limited = False
    # Un presupuesto por partido preserva alternativas para las demás competencias.
    quota = max(1, 3500 // max(1, len(inputs.matches)))
    for mid in inputs.matches:
        if mid in locks:
            options[mid] = [locks[mid]]
            continue
        options[mid] = []
        if (
            competitions is not None
            and inputs.matches[mid].draw.competition_id not in competitions
        ):
            continue
        if monotonic() - started >= 2:
            limited = True
            continue
        # Alternar franjas y canchas evita que la primera sede agote el presupuesto.
        spans = deque(
            (court, iter(range(span.start, span.end, inputs.settings["step"])))
            for court, windows in sorted(inputs.windows.items())
            for span in windows
        )
        while spans:
            if len(options[mid]) >= quota or monotonic() - started >= 2:
                limited = True
                break
            court, starts = spans.popleft()
            start = next(starts, None)
            if start is None:
                continue
            spans.append((court, starts))
            candidate = inputs.candidate(mid, court, start)
            if candidate:
                options[mid].append(candidate)
    proposal = solve(
        options, inputs.dependencies, inputs.travel, locks.values(), seconds=seconds
    )
    status = proposal.status
    if limited:
        status = {"OPTIMAL": "FEASIBLE", "INFEASIBLE": "UNKNOWN"}.get(status, status)
    return (
        proposal,
        status,
        {
            "complete_status": (
                "FEASIBLE"
                if not proposal.pending
                else "INFEASIBLE_ON_GRID"
                if status == "OPTIMAL" and not limited and competitions is None
                else "UNKNOWN"
            ),
            "empty_domains": [
                mid for mid, candidates in options.items() if not candidates
            ],
            "seconds": monotonic() - started,
            "solver_seconds": proposal.seconds,
            "greedy_count": proposal.greedy_count,
            "greedy_seconds": proposal.greedy_seconds,
            "constraints": proposal.constraints,
            "limited": limited,
            "candidates": sum(map(len, options.values())),
            "matches": len(options),
            "unmarked": sum(c.unmarked for c in proposal.assignments),
            "missed_preferences": sum(
                c.missed_preferences for c in proposal.assignments
            ),
        },
    )
