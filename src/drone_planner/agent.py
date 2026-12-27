"""The drone: where it is, where it is going and which moves it can make."""

from __future__ import annotations

from dataclasses import dataclass

from drone_planner.config import Cell

# The order matters. The obstacle filter moves its particles once per candidate move,
# so a different order would give different results for the same seed.
MOVES: tuple[Cell, ...] = (
    (0, 0),
    (0, 1),
    (0, -1),
    (1, 0),
    (-1, 0),
    (1, 1),
    (1, -1),
    (-1, 1),
    (-1, -1),
)


@dataclass(frozen=True)
class DroneAgent:
    """A drone that moves one cell at a time, in eight directions, or hovers."""

    start: Cell
    goal: Cell
    grid_size: int
    allow_border_cells: bool = False

    def next_positions(self, position: Cell) -> list[Cell]:
        """Return the cells the drone may try from ``position``, hovering included.

        Obstacles are not considered here; the search checks them.
        """
        # The original condition was ``0 < row``, which shuts out row 0 and column 0.
        lowest = 0 if self.allow_border_cells else 1
        return [
            (row, column)
            for row, column in ((position[0] + dr, position[1] + dc) for dr, dc in MOVES)
            if lowest <= row < self.grid_size and lowest <= column < self.grid_size
        ]
