"""Distance estimates that guide the search."""

from __future__ import annotations

from collections.abc import Callable

from drone_planner.config import Cell

Heuristic = Callable[[Cell, Cell], int]


def manhattan(a: Cell, b: Cell) -> int:
    """Return the row distance plus the column distance.

    A diagonal move costs 1 but reduces this value by 2, so with diagonal moves it
    can overestimate the true cost and A* may return a path that is not the shortest.
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def chebyshev(a: Cell, b: Cell) -> int:
    """Return the larger of the row and column distances.

    This is the exact number of moves on an empty grid with diagonal moves, so it
    never overestimates.
    """
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))
