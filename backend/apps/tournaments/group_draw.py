"""Generación de borradores de grupos por identificador de inscripción."""

from itertools import combinations
from random import Random

DRAW_VERSION = 1


def group_sizes(count: int, preferred: int) -> tuple[int, ...]:
    if preferred not in (3, 4):
        raise ValueError("Elegí grupos de tres o cuatro parejas.")
    candidates = range((count + 3) // 4, count // 3 + 1)
    if count < 3 or not candidates:
        raise ValueError("No hay una distribución en grupos de tres o cuatro.")
    groups = max(candidates) if preferred == 3 else min(candidates)
    fours = count - 3 * groups
    return (3,) * (groups - fours) + (4,) * fours


def validate_groups(entries, groups):
    assigned = [entry for group in groups for entry in group]
    if any(len(group) not in (3, 4) for group in groups):
        raise ValueError("Cada grupo debe tener tres o cuatro parejas.")
    if len(set(assigned)) != len(assigned) or sorted(entries) != sorted(assigned):
        raise ValueError(
            "Cada inscripción habilitada debe aparecer exactamente una vez."
        )


def draw_groups(entries, preferred: int, seed: int, seeded=()):
    """Los cabezas de serie son una selección explícita del organizador."""
    roster = sorted(entries)
    sizes = group_sizes(len(roster), preferred)
    heads = sorted(seeded)
    if len(set(roster)) != len(roster):
        raise ValueError("Hay inscripciones repetidas.")
    if (
        len(set(heads)) != len(heads)
        or not set(heads) <= set(roster)
        or len(heads) > len(sizes)
    ):
        raise ValueError("Revisá los cabezas de serie seleccionados.")
    rng = Random(seed)
    remaining = sorted(set(roster) - set(heads))
    rng.shuffle(heads)
    rng.shuffle(remaining)
    groups = []
    for index, size in enumerate(sizes):
        group = heads[index : index + 1]
        group.extend(remaining.pop() for _ in range(size - len(group)))
        groups.append(tuple(group))
    validate_groups(roster, groups)
    return tuple(groups)


def round_robin(group):
    if len(group) not in (3, 4) or len(set(group)) != len(group):
        raise ValueError("El grupo requiere tres o cuatro parejas distintas.")
    return tuple(combinations(group, 2))
