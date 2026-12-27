"""Construye rondas a partir de un orden de entrada ya autorizado."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Slot:
    origin: str
    identifier: int


@dataclass(frozen=True)
class Tie:
    identifier: int
    left: Slot
    right: Slot


def knockout_rounds(positions):
    """None representa un bye explícito. Un pase libre no genera partido."""
    size = len(positions)
    entries = [entry for entry in positions if entry is not None]
    if len(entries) < 2 or size != 1 << (len(entries) - 1).bit_length():
        raise ValueError("Revisá el tamaño del cuadro y los pases libres.")
    if len(entries) != len(set(entries)):
        raise ValueError("Una pareja aparece en más de una posición.")
    slots = [None if entry is None else Slot("entry", entry) for entry in positions]
    rounds = []
    serial = 0
    while len(slots) > 1:
        following = []
        matches = []
        for left, right in zip(slots[::2], slots[1::2], strict=True):
            if left is None and right is None:
                raise ValueError("Dos pases libres no pueden enfrentarse.")
            if left is None or right is None:
                following.append(left or right)
                continue
            serial += 1
            matches.append(Tie(serial, left, right))
            following.append(Slot("winner", serial))
        rounds.append(tuple(matches))
        slots = following
    return tuple(rounds)
