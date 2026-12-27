import pytest

from apps.tournaments.set_scores import (
    match_winner,
    regular_set_winner,
    tiebreak_winner,
)


@pytest.mark.parametrize("winner,loser", [(6, 0), (6, 4), (7, 5), (7, 6)])
def test_completed_set(winner, loser):
    assert regular_set_winner(winner, loser) == 0
    assert regular_set_winner(loser, winner) == 1


@pytest.mark.parametrize(
    "left,right", [(6, 5), (6, 6), (7, 4), (8, 6), (5, 1), (6, -1), (True, 6)]
)
def test_invalid_or_unfinished_set(left, right):
    with pytest.raises(ValueError):
        regular_set_winner(left, right)


@pytest.mark.parametrize("left,right", [(7, 0), (7, 5), (8, 6), (17, 15)])
def test_tiebreak_stops_at_first_valid_margin(left, right):
    assert tiebreak_winner(left, right) == 0
    assert tiebreak_winner(right, left) == 1


@pytest.mark.parametrize("left,right", [(7, 6), (8, 5), (6, 4), (10, 10)])
def test_tiebreak_rejects_unfinished_or_extra_points(left, right):
    with pytest.raises(ValueError):
        tiebreak_winner(left, right)


@pytest.mark.parametrize("deciding,last", [(None, (7, 5)), (10, (12, 10))])
def test_match_progress(deciding, last):
    parameters = dict(
        sets_to_win=2,
        games_per_set=6,
        tiebreak_points=7,
        deciding_supertiebreak_points=deciding,
    )
    split = [(6, 2), (3, 6)]
    assert match_winner(split, parameters) is None
    assert match_winner([*split, last], parameters) == 0
    with pytest.raises(ValueError):
        match_winner([*split, last, (6, 3)], parameters)


def test_tiebreak_detail_belongs_to_actual_winner():
    from apps.tournaments.set_scores import validate_tiebreaks

    parameters = {"tiebreak_points": 7, "deciding_supertiebreak_points": 10}
    validate_tiebreaks([(7, 6)], {"1": [8, 6]}, parameters)
    for points in ([7, 6], [5, 7]):
        with pytest.raises(ValueError):
            validate_tiebreaks([(7, 6)], {"1": points}, parameters)
