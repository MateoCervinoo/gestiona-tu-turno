from dataclasses import replace

import pytest

from apps.tournaments.scheduling import (
    Assignment,
    Interval,
    resource_conflicts,
    window_conflicts,
)


@pytest.fixture
def match():
    return Assignment(
        1,
        1,
        10,
        Interval(100, 150),
        frozenset({1, 2}),
        frozenset({3}),
        10,
        5,
        "America/Argentina/Cordoba",
    )


def test_resource_boundaries(match):
    other = replace(match, match=2, interval=Interval(154, 200))
    assert resource_conflicts(other, match, {}) == ["court", "participant"]
    other = replace(other, court=2, club=20, interval=Interval(170, 220))
    assert resource_conflicts(match, other, {(10, 20): 0}) == ["same_day_club"]
    # A las 03:00 UTC comienza el día siguiente en Córdoba.
    match = replace(match, interval=Interval(125, 175))
    other = replace(other, interval=Interval(195, 245))
    assert resource_conflicts(match, other, {}) == ["missing_travel"]
    assert resource_conflicts(match, other, {(10, 20): 10}) == []
    assert resource_conflicts(match, other, {(10, 20): 11}) == ["participant"]


def test_discontinuous_windows_and_blackouts(match):
    touching = [Interval(90, 100), Interval(150, 160)]
    assert (
        window_conflicts(match, [match.interval], [match.interval], touching, touching)
        == []
    )
    assert window_conflicts(
        match,
        [Interval(95, 115), Interval(116, 155)],
        [],
        [Interval(120, 130)],
        [Interval(140, 155)],
    ) == ["court_window", "phase_window", "blocked", "unavailable"]


def test_global_priority_and_dependencies(match):
    from apps.tournaments.schedule_solver import Candidate, solve

    def candidate(mid, start, unmarked):
        return Candidate(
            replace(match, match=mid, interval=Interval(start, start + 50)), unmarked, 0
        )

    early = candidate(1, 100, 1)
    late = candidate(1, 160, 0)
    next_round = candidate(2, 160, 0)
    assert solve({1: [early, late]}, {}, {}).assignments == (late,)
    proposal = solve({1: [early, late], 2: [next_round]}, {2: [1]}, {})
    assert proposal.status == "OPTIMAL"
    assert proposal.assignments == (early, next_round)
    assert solve({1: [late], 2: [next_round]}, {2: [1]}, {}).pending == (2,)
    assert (
        solve({1: [late], 2: [next_round]}, {}, {}, [late, next_round]).status
        == "INFEASIBLE"
    )
    assert solve({1: [early]}, {}, {}, seconds=0).status == "UNKNOWN"


def test_organizer_group_positions_survive_classification():
    from apps.tournaments.group_slots import resolve_group_slots, validate_group_slots

    groups = [{"number": 1, "entries": [8, 9, 10]}, {"number": 2, "entries": [5, 6, 7]}]
    slots = [(1, 1), (2, 2), (2, 1), (1, 2)]
    rounds = validate_group_slots(groups, 2, slots)
    assert [len(stage) for stage in rounds] == [2, 1]
    origins = {
        8: {"group": 1, "position": 1},
        6: {"group": 2, "position": 2},
        5: {"group": 2, "position": 1},
        10: {"group": 1, "position": 2},
    }
    assert resolve_group_slots(slots, origins) == [8, 6, 5, 10]
    with pytest.raises(ValueError):
        validate_group_slots(groups, 2, slots[:3] + [slots[0]])


def test_impossible_applies_to_whole_club_only(match):
    from apps.tournaments.scheduling import AvailabilityBlock, availability_at

    blocks = [
        AvailabilityBlock(10, Interval(140, 160), "impossible"),
        AvailabilityBlock(20, Interval(100, 125), "available"),
        AvailabilityBlock(20, Interval(125, 150), "preferred"),
    ]
    assert availability_at(replace(match, court=3), blocks) == "impossible"
    assert availability_at(replace(match, club=20), blocks) == "available"
    assert availability_at(replace(match, club=30), blocks) == "unmarked"


def test_same_calendar_day_across_competitions_and_midnight(match):
    # 02:59 UTC todavía pertenece al día anterior de Córdoba.
    late = replace(match, interval=Interval(150, 179), rest=5)
    next_day = replace(
        match, match=9, court=3, club=21, interval=Interval(190, 230), rest=5
    )
    assert resource_conflicts(late, next_day, {(10, 21): 6}) == []
    assert resource_conflicts(late, next_day, {(10, 21): 7}) == ["participant"]
    same_day = replace(next_day, interval=Interval(175, 230))
    assert resource_conflicts(late, same_day, {(10, 21): 0}) == ["same_day_club"]
