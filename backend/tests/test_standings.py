from apps.tournaments.standings import Outcome, played_outcome, standings, walkover


def test_multiple_tie_uses_differences():
    outcomes = [
        Outcome(1, 2, (2, 0), (12, 0)),
        Outcome(2, 3, (2, 0), (12, 4)),
        Outcome(3, 1, (2, 0), (12, 6)),
    ]
    rows = standings([1, 2, 3], outcomes)
    assert [row.entry for row in rows] == [1, 3, 2]
    assert [row.position for row in rows] == [1, 2, 3]
    assert all(row.played == 2 for row in rows)


def test_direct_result_precedes_differences():
    outcomes = [walkover(1, 2, "sets_only"), walkover(2, 3, "six_zero")]
    rows = standings([1, 2, 3], outcomes)
    assert [row.entry for row in rows] == [1, 2, 3]
    assert rows[0].games_for == 0
    assert rows[1].games_for == 12


def test_unresolved_tie_has_no_position():
    assert all(row.position is None for row in standings([1, 2, 3], []))


def test_retirement_uses_completed_sets_and_played_games():
    params = dict(
        sets_to_win=2,
        games_per_set=6,
        tiebreak_points=7,
        deciding_supertiebreak_points=10,
    )
    assert played_outcome(
        [1, 2], [(6, 4)], params, retired=0, unfinished=(1, 2)
    ) == Outcome(2, 1, (0, 1), (6, 7))
    assert played_outcome([1, 2], [(6, 4), (3, 6), (10, 8)], params) == Outcome(
        1, 2, (2, 1), (19, 18)
    )
