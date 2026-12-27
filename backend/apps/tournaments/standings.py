"""Tabla de grupo calculada a partir de revisiones finales vigentes."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby


@dataclass(frozen=True)
class Outcome:
    winner: int
    loser: int
    sets: tuple[int, int]
    games: tuple[int, int]


def walkover(winner, loser, award):
    if award not in ("sets_only", "six_zero"):
        raise ValueError("Indicá cómo se adjudican los dos sets del walkover.")
    return Outcome(winner, loser, (2, 0), (12 if award == "six_zero" else 0, 0))


@dataclass
class Standing:
    entry: int
    won: int = 0
    lost: int = 0
    sets_for: int = 0
    sets_against: int = 0
    games_for: int = 0
    games_against: int = 0
    position: int | None = None

    @property
    def played(self):
        return self.won + self.lost

    @property
    def difference(self):
        return self.sets_for - self.sets_against, self.games_for - self.games_against


def standings(entries, outcomes):
    table = {entry: Standing(entry) for entry in entries}
    direct = {}
    for result in outcomes:
        pair = frozenset((result.winner, result.loser))
        if len(pair) != 2 or not pair <= table.keys() or pair in direct:
            raise ValueError("El resultado no corresponde a un cruce único del grupo.")
        direct[pair] = result.winner
        winner, loser = table[result.winner], table[result.loser]
        winner.won += 1
        loser.lost += 1
        for index, row in enumerate((winner, loser)):
            row.sets_for += result.sets[index]
            row.sets_against += result.sets[1 - index]
            row.games_for += result.games[index]
            row.games_against += result.games[1 - index]

    by_wins = defaultdict(list)
    for row in table.values():
        by_wins[row.won].append(row)
    ordered = []
    for wins in sorted(by_wins, reverse=True):
        cohort = by_wins[wins]
        head = (
            direct.get(frozenset(row.entry for row in cohort))
            if len(cohort) == 2
            else None
        )

        def key(row):
            return (row.entry == head, *row.difference)

        for _, tied in groupby(sorted(cohort, key=key, reverse=True), key):
            rows = list(tied)
            if len(rows) == 1:
                rows[0].position = len(ordered) + 1
            ordered.extend(rows)
    return ordered


def played_outcome(entries, sets, parameters, *, retired=None, unfinished=None):
    """Los games del set en curso solo se incorporan en caso de abandono."""
    from .set_scores import match_winner

    victor = match_winner(sets, parameters)
    if retired is not None:
        if retired not in (0, 1) or victor is not None:
            raise ValueError("El abandono requiere un partido sin ganador previo.")
        victor = 1 - retired
    elif victor is None or unfinished is not None:
        raise ValueError("Se requiere un marcador final válido.")
    totals = [0, 0]
    games = [0, 0]
    for left, right in sets:
        totals[int(right > left)] += 1
        games[0] += left
        games[1] += right
    if unfinished is not None:
        left, right = unfinished
        if any(type(x) is not int or x < 0 for x in unfinished):
            raise ValueError("El marcador interrumpido contiene un valor inválido.")
        high, low = max(unfinished), min(unfinished)
        deciding = len(sets) == 2 and parameters["deciding_supertiebreak_points"]
        if deciding:
            complete = high >= deciding and high - low >= 2
        else:
            complete = high >= 7 or (high == 6 and low <= 4)
        if complete:
            raise ValueError("El set indicado como interrumpido ya terminó.")
        games[0] += left
        games[1] += right
    other = 1 - victor
    return Outcome(
        entries[victor],
        entries[other],
        (totals[victor], totals[other]),
        (games[victor], games[other]),
    )
