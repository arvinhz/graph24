"""Population, sampling, and an exact, witness-free label oracle."""

from __future__ import annotations

from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement
from random import Random

Puzzle = tuple[int, int, int, int]
POPULATION = tuple(combinations_with_replacement(range(1, 10), 4))
DEFAULT_SEED = 24
TARGET = 24


def sample(size: int, seed: int = DEFAULT_SEED) -> list[Puzzle]:
    """The first five cover both strata; the remaining shuffled cases follow."""
    if not 1 <= size <= len(POPULATION):
        raise ValueError(f"Sample size must be between 1 and {len(POPULATION)}.")
    order = list(POPULATION)
    Random(seed).shuffle(order)
    pilot = []
    quota = {True: 4, False: 1}
    for digits in order:
        label = is_solvable(digits)
        if quota[label]:
            pilot.append(digits)
            quota[label] -= 1
        if len(pilot) == 5:
            break
    return (pilot + [digits for digits in order if digits not in pilot])[:size]


def puzzle_id(digits: Puzzle) -> str:
    return "".join(map(str, digits))


@lru_cache(maxsize=len(POPULATION))
def is_solvable(digits: Puzzle) -> bool:
    """Subset DP over digit *positions*, so duplicate values remain distinct leaves."""
    values: dict[int, set[Fraction]] = {}
    for mask in range(1, 1 << len(digits)):
        if mask.bit_count() == 1:
            values[mask] = {Fraction(digits[mask.bit_length() - 1])}
            continue
        reachable: set[Fraction] = set()
        left = (mask - 1) & mask
        while left:
            right = mask ^ left
            if left < right:
                for a in values[left]:
                    for b in values[right]:
                        reachable.update((a + b, a * b, a - b, b - a))
                        if b:
                            reachable.add(a / b)
                        if a:
                            reachable.add(b / a)
            left = (left - 1) & mask
        values[mask] = reachable
    return TARGET in values[(1 << len(digits)) - 1]
