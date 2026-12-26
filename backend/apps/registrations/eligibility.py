from datetime import date, datetime
from zoneinfo import ZoneInfo

from apps.accounts.age import age_on


def start_date(snapshot: dict) -> date:
    first = min(
        datetime.fromisoformat(window["start"]) for window in snapshot["windows"]
    )
    return first.astimezone(ZoneInfo(snapshot["timezone"])).date()


def requires_age_exception(
    birth_date: date, tournament_start: date, division_parameters: dict
) -> bool:
    age = age_on(birth_date, tournament_start)
    minimum = division_parameters["minimum_age"]
    maximum = division_parameters["maximum_age"]
    return (minimum is not None and age < minimum) or (
        maximum is not None and age > maximum
    )
