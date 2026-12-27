import pytest

from apps.tournaments.bracket import Slot, knockout_rounds


@pytest.mark.parametrize("size", [2, 4, 8, 16, 32, 64])
def test_knockout_dependencies(size):
    rounds = knockout_rounds(list(range(size)))
    seen = set()
    for draws in rounds:
        for match in draws:
            assert all(
                s.origin == "entry" or s.identifier in seen
                for s in (match.left, match.right)
            )
        seen.update(match.identifier for match in draws)
    assert len(seen) == size - 1
    assert len(rounds[-1]) == 1


def test_bye_is_not_a_match():
    first, final = knockout_rounds([1, None, 2, 3])
    assert len(first) == 1
    assert final[0].left == Slot("entry", 1)
    assert final[0].right == Slot("winner", first[0].identifier)


@pytest.mark.parametrize(
    "slots", [[1], [1, 2, 3], [1, 2, 2, None], [None, None, 1, 2, 3, 4, 5, 6]]
)
def test_invalid_layout(slots):
    with pytest.raises(ValueError):
        knockout_rounds(slots)
