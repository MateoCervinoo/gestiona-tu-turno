import pytest

from apps.tournaments.group_draw import (
    draw_groups,
    group_sizes,
    round_robin,
    validate_groups,
)


def test_draw_is_reproducible_and_covers_roster():
    entries = range(11)
    groups = draw_groups(entries, 4, 78, [1, 5, 8])
    assert groups == draw_groups(reversed(entries), 4, 78, [8, 5, 1])
    assert tuple(map(len, groups)) == (3, 4, 4)
    assert sorted(entry for group in groups for entry in group) == list(entries)
    for group in groups:
        assert len(set(group) & {1, 5, 8}) == 1
        matches = round_robin(group)
        assert (
            len({frozenset(match) for match in matches})
            == len(group) * (len(group) - 1) // 2
        )


@pytest.mark.parametrize("size", [0, 1, 2, 5])
def test_impossible_sizes(size):
    with pytest.raises(ValueError):
        group_sizes(size, 3)


def test_preference_and_manual_validation():
    assert group_sizes(12, 3) == (3, 3, 3, 3)
    assert group_sizes(12, 4) == (4, 4, 4)
    with pytest.raises(ValueError):
        validate_groups(range(6), [(0, 1, 2), (2, 4, 5)])
    with pytest.raises(ValueError):
        draw_groups([1, 1, 2], 3, 4)
