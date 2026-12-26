from datetime import date


def age_on(birth_date: date, reference_date: date) -> int:
    birthday_pending = (reference_date.month, reference_date.day) < (birth_date.month, birth_date.day)
    return reference_date.year - birth_date.year - birthday_pending
