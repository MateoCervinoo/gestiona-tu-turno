"""Posiciones elegidas por el organizador antes de conocer los clasificados."""

from .bracket import knockout_rounds


def validate_group_slots(groups, qualifying, slots):
    expected = {
        (group["number"], place)
        for group in groups
        for place in range(1, min(qualifying, len(group["entries"])) + 1)
    }
    filled = [slot for slot in slots if slot is not None]
    if len(filled) != len(expected) or set(filled) != expected:
        raise ValueError("Incluí una vez cada posición clasificatoria de los grupos.")
    serial = {slot: number for number, slot in enumerate(sorted(expected), 1)}
    return knockout_rounds([serial[slot] if slot else None for slot in slots])


def resolve_group_slots(slots, origins):
    entries = {
        (value["group"], value["position"]): key for key, value in origins.items()
    }
    try:
        return [entries[tuple(slot)] if slot else None for slot in slots]
    except KeyError as exc:
        raise ValueError("Todavía falta resolver una posición clasificatoria.") from exc
