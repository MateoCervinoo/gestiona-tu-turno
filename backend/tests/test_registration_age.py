from datetime import date

import pytest

from apps.registrations.eligibility import requires_age_exception, start_date


def test_start_uses_earliest_published_instant_in_tournament_zone():
    snapshot = {
        "timezone": "America/Argentina/Cordoba",
        "windows": [
            {"start": "2027-01-02T16:00:00+00:00"},
            {"start": "2027-01-02T01:00:00+00:00"},
        ],
    }
    assert start_date(snapshot) == date(2027, 1, 1)


@pytest.mark.parametrize(
    ("birth", "minimum", "maximum", "required"),
    [
        (date(1992, 1, 1), 40, None, True),
        (date(1987, 1, 2), 40, None, True),
        (date(1987, 1, 1), 40, 40, False),
        (date(1986, 1, 1), None, 40, True),
        (date(1992, 1, 1), None, None, False),
    ],
)
def test_competition_age_limits(birth, minimum, maximum, required):
    parameters = {"minimum_age": minimum, "maximum_age": maximum}
    assert requires_age_exception(birth, date(2027, 1, 1), parameters) is required
