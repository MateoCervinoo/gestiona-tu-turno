"""Validación del marcador final en games de un set ordinario."""


def regular_set_winner(left: int, right: int) -> int:
    """Devuelve el lado ganador (0 o 1). No recibe puntos de tie-break."""
    if any(type(value) is not int or value < 0 for value in (left, right)):
        raise ValueError("Los games deben ser enteros no negativos.")
    high, low = max(left, right), min(left, right)
    if not ((high == 6 and low <= 4) or (high == 7 and low in (5, 6))):
        raise ValueError("El marcador no corresponde a un set ordinario terminado.")
    return 0 if left > right else 1


def tiebreak_winner(left: int, right: int, target: int = 7) -> int:
    if (
        any(type(value) is not int or value < 0 for value in (left, right, target))
        or target < 1
    ):
        raise ValueError(
            "Los puntos y el objetivo del desempate deben ser enteros válidos."
        )
    high, low = max(left, right), min(left, right)
    if high != max(target, low + 2):
        raise ValueError(
            "El desempate debe terminar al alcanzar el objetivo con diferencia de dos."
        )
    return 0 if left > right else 1


def match_winner(sets, parameters):
    """Evalúa sets completos de una revisión y permite un marcador aún parcial."""
    if (
        parameters.get("sets_to_win"),
        parameters.get("games_per_set"),
        parameters.get("tiebreak_points"),
    ) != (2, 6, 7):
        raise ValueError("El formato no corresponde a las reglas autorizadas.")
    if "deciding_supertiebreak_points" not in parameters:
        raise ValueError("Falta definir el formato del set decisivo.")
    deciding = parameters["deciding_supertiebreak_points"]
    if deciding not in (None, 10):
        raise ValueError("El desempate decisivo debe jugarse a diez puntos.")
    wins = [0, 0]
    for left, right in sets:
        if 2 in wins:
            raise ValueError("El partido ya tenía ganador antes del último set.")
        if wins == [1, 1] and deciding:
            side = tiebreak_winner(left, right, deciding)
        else:
            side = regular_set_winner(left, right)
        wins[side] += 1
    return wins.index(2) if 2 in wins else None


def validate_tiebreaks(sets, details, parameters):
    for ordinal, points in details.items():
        try:
            index = int(ordinal) - 1
        except (TypeError, ValueError) as exc:
            raise ValueError("El desempate debe indicar el número del set.") from exc
        if str(index + 1) != ordinal or not 0 <= index < len(sets):
            raise ValueError("El desempate refiere a un set inexistente.")
        left, right = sets[index]
        if sorted((left, right)) != [6, 7] or (
            index == 2 and parameters["deciding_supertiebreak_points"]
        ):
            raise ValueError(
                "Solo el set ordinario 7–6 admite el detalle de tie-break."
            )
        if tiebreak_winner(
            *points, parameters["tiebreak_points"]
        ) != regular_set_winner(left, right):
            raise ValueError("El ganador del desempate no coincide con el set.")
