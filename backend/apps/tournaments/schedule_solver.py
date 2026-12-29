"""Selección global entre asignaciones candidatas previamente validadas."""

from dataclasses import dataclass
from itertools import combinations
from time import monotonic

from ortools.sat.python import cp_model

from .scheduling import Assignment, resource_conflicts


@dataclass(frozen=True)
class Candidate:
    assignment: Assignment
    unmarked: int
    missed_preferences: int
    moved: int = 0


@dataclass(frozen=True)
class Proposal:
    status: str
    assignments: tuple[Candidate, ...]
    pending: tuple[int, ...]
    seconds: float
    constraints: int
    greedy_count: int
    greedy_seconds: float


def greedy(options, dependencies, travel, locked, deadline):
    """Incumbente válido para conservar progreso si se alcanza el límite."""
    selected = {c.assignment.match: c for c in locked}
    waiting = set(options) - selected.keys()
    while waiting and monotonic() < deadline:
        progress = False
        for mid in sorted(waiting, key=lambda key: (len(options[key]), key)):
            if not set(dependencies.get(mid, ())) <= selected.keys():
                continue

            def priority(item):
                slot = item.assignment
                prior = [
                    other.assignment
                    for other in selected.values()
                    if other.assignment.possible_players & slot.possible_players
                ]
                waits = [
                    slot.interval.start - earlier.interval.end
                    for earlier in prior
                    if earlier.interval.end <= slot.interval.start
                ]
                court_count = sum(
                    other.assignment.court == slot.court for other in selected.values()
                )
                return (
                    item.unmarked,
                    item.missed_preferences,
                    item.moved,
                    slot.interval.start,
                    min(waits, default=0),
                    sum(old.club != slot.club for old in prior),
                    court_count,
                )

            for c in sorted(options[mid], key=priority):
                if monotonic() >= deadline:
                    return tuple(selected.values())
                if any(
                    selected[p].assignment.interval.end > c.assignment.interval.start
                    for p in dependencies.get(mid, ())
                ):
                    continue
                if any(
                    resource_conflicts(c.assignment, a.assignment, travel)
                    for a in selected.values()
                ):
                    continue
                selected[mid] = c
                break
            waiting.remove(mid)
            progress = True
        if not progress:
            break
    return tuple(selected.values())


def solve(options, dependencies, travel, locked=(), seconds=3.0):
    """options contiene todos los partidos, incluso los que carecen de candidatos."""
    started = monotonic()
    deadline = started + max(0, min(seconds, 10))
    model = cp_model.CpModel()
    choices = {}
    lock_set = set(locked)

    def result(status, selected=()):
        pending = tuple(sorted(set(options) - {c.assignment.match for c in selected}))
        return Proposal(
            status,
            tuple(selected),
            pending,
            monotonic() - started,
            len(model.proto.constraints),
            len(incumbent),
            greedy_seconds,
        )

    locked_by_match = {c.assignment.match: c for c in lock_set}
    compatible_locks = (
        len(locked_by_match) == len(lock_set)
        and all(c in options.get(mid, ()) for mid, c in locked_by_match.items())
        and not any(
            resource_conflicts(a.assignment, b.assignment, travel)
            for a, b in combinations(lock_set, 2)
        )
        and all(
            parent in locked_by_match
            and locked_by_match[parent].assignment.interval.end
            <= c.assignment.interval.start
            for mid, c in locked_by_match.items()
            for parent in dependencies.get(mid, ())
        )
    )
    incumbent = (
        greedy(options, dependencies, travel, lock_set, deadline)
        if compatible_locks
        else ()
    )
    greedy_seconds = monotonic() - started

    def interrupted():
        return result("FEASIBLE", incumbent) if incumbent else result("UNKNOWN")

    for match, candidates in options.items():
        variables = []
        for candidate in candidates:
            if monotonic() >= deadline:
                return interrupted()
            if (
                candidate.assignment.match != match
                or min(candidate.unmarked, candidate.missed_preferences) < 0
            ):
                raise ValueError("Candidato inconsistente.")
            if candidate in choices:
                raise ValueError("Candidato duplicado.")
            variable = model.new_bool_var(f"m{match}_{len(choices)}")
            choices[candidate] = variable
            variables.append(variable)
        model.add_at_most_one(variables)

    if not lock_set.issubset(choices):
        return result("INFEASIBLE")
    for candidate in lock_set:
        model.add(choices[candidate] == 1)
    for candidate, variable in choices.items():
        match = candidate.assignment
        for predecessor in dependencies.get(match.match, ()):
            allowed = [
                choices[c]
                for c in options.get(predecessor, ())
                if c.assignment.interval.end <= match.interval.start
            ]
            model.add(variable <= sum(allowed))
    for a, b in combinations(choices, 2):
        if monotonic() >= deadline:
            return interrupted()
        if a.assignment.match != b.assignment.match and resource_conflicts(
            a.assignment, b.assignment, travel
        ):
            model.add_at_most_one(choices[a], choices[b])

    max_missed = sum(
        max((c.missed_preferences for c in group), default=0)
        for group in options.values()
    )
    max_unmarked = sum(
        max((c.unmarked for c in group), default=0) for group in options.values()
    )
    coverage_weight = (max_unmarked + 1) * (max_missed + 1)
    score = sum(
        v * (coverage_weight - c.unmarked * (max_missed + 1) - c.missed_preferences)
        for c, v in choices.items()
    )
    # A igualdad de cobertura y preferencias, conservar asignaciones oficiales y
    # adelantar el cierre. Las cotas dependen de esta instancia.
    if choices:
        base = min(c.assignment.interval.start for c in choices)
        horizon = max(c.assignment.interval.end for c in choices) - base
        makespan = model.new_int_var(0, horizon, "completion")
        for c, variable in choices.items():
            model.add(makespan >= c.assignment.interval.end - base).only_enforce_if(
                variable
            )
        changes = sum(c.moved * variable for c, variable in choices.items())
        score = (score * (len(options) + 1) - changes) * (horizon + 1) - makespan
    model.maximize(score)
    remaining = deadline - monotonic()
    if remaining <= 0:
        return interrupted()
    chosen = set(incumbent)
    for candidate, variable in choices.items():
        model.add_hint(variable, int(candidate in chosen))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = remaining
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    selected = ()
    if status in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        selected = tuple(c for c, variable in choices.items() if solver.value(variable))
    if status == cp_model.FEASIBLE and len(selected) < len(incumbent):
        return interrupted()
    if status == cp_model.UNKNOWN:
        return interrupted()
    return result(solver.status_name(status), selected)
