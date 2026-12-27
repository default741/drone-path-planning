"""The simulated world: roads, houses, trees and moving birds."""

from __future__ import annotations

import numpy as np

from drone_planner.config import Cell, EnvironmentConfig


class DroneEnvironment:
    """A random square map whose birds move on request.

    Houses and trees are static obstacles. Birds do a random walk and may pass over
    anything. Roads are scenery: they only limit where trees (and, with
    ``separate_houses``, houses) can be placed.

    The order of the random draws is part of the behaviour: changing it changes the
    map that a seed produces.
    """

    def __init__(
        self,
        grid_size: int,
        rng: np.random.RandomState,
        config: EnvironmentConfig | None = None,
        separate_houses: bool = False,
    ) -> None:
        self.grid_size = grid_size
        self._rng = rng
        self._config = config or EnvironmentConfig()
        self._separate_houses = separate_houses
        counts = self._config.counts_for(grid_size)

        self.roads = self._place_roads()
        self.houses = self._place_houses(rng.randint(*counts.houses))
        self.trees = self._place_trees(rng.randint(*counts.trees))
        self.birds = self._place_birds(rng.randint(*counts.birds))
        self.static_obstacles = frozenset(self.houses | self.trees)

        self._static_mask = np.zeros((grid_size, grid_size), dtype=bool)
        for cell in self.static_obstacles:
            self._static_mask[cell] = True
        self.occupied = self._occupancy()
        self.bird_history: list[list[Cell]] = [self.birds]

    def _place_roads(self) -> set[Cell]:
        """Turn each row and each column into a road with a fixed probability."""
        size = self.grid_size
        road_rows = self._rng.rand(size) < self._config.road_probability
        road_columns = self._rng.rand(size) < self._config.road_probability
        return {
            (row, column)
            for row in range(size)
            for column in range(size)
            if road_rows[row] or road_columns[column]
        }

    def _place_houses(self, count: int) -> set[Cell]:
        """Place rectangular houses, clipped at the edge of the grid."""
        houses: set[Cell] = set()
        for _ in range(count):
            top = self._rng.randint(0, self.grid_size)
            left = self._rng.randint(0, self.grid_size)
            width = self._rng.randint(*self._config.house_side)
            height = self._rng.randint(*self._config.house_side)
            house = {
                (row, column)
                for row in range(top, min(top + height, self.grid_size))
                for column in range(left, min(left + width, self.grid_size))
            }
            if self._separate_houses:
                # The original meant to do both checks, but compared tuples with
                # lists and cells with coordinates, so neither ever took effect.
                house -= self.roads
                if house & houses:
                    continue
            houses |= house
        return houses

    def _place_trees(self, drawn: int) -> set[Cell]:
        """Place ``drawn + 1`` trees on cells without a road, house or other tree."""
        trees: set[Cell] = set()
        blocked = self.roads | self.houses
        self._require_space(self.grid_size**2 - len(blocked), drawn + 1, "trees")
        while len(trees) <= drawn:
            cell = self._random_cell()
            if cell not in blocked:
                trees.add(cell)
        return trees

    def _place_birds(self, drawn: int) -> list[Cell]:
        """Place ``drawn + 1`` birds on different cells."""
        birds: list[Cell] = []
        self._require_space(self.grid_size**2, drawn + 1, "birds")
        while len(birds) <= drawn:
            cell = self._random_cell()
            if cell not in birds:
                birds.append(cell)
        return birds

    def _require_space(self, free: int, needed: int, what: str) -> None:
        """Fail early: the placement loops would otherwise never end."""
        if free < needed:
            raise ValueError(
                f"A {self.grid_size}x{self.grid_size} grid has only {free} free cells "
                f"for {needed} {what}. Use a larger grid or another seed."
            )

    def _random_cell(self) -> Cell:
        row, column = self._rng.randint(0, self.grid_size, size=2)
        return int(row), int(column)

    def _occupancy(self) -> np.ndarray:
        """Return a grid that is True where a house, tree or bird is."""
        occupied = self._static_mask.copy()
        for bird in self.birds:
            occupied[bird] = True
        return occupied

    def is_inside(self, cell: Cell) -> bool:
        """Return whether the cell lies on the grid."""
        return 0 <= cell[0] < self.grid_size and 0 <= cell[1] < self.grid_size

    def free_cells(self) -> list[Cell]:
        """Return the cells without a house or tree, in row order."""
        rows, columns = np.nonzero(~self._static_mask)
        return [(int(row), int(column)) for row, column in zip(rows, columns, strict=True)]

    def move_birds(self) -> None:
        """Move each bird by at most one cell in each direction and record the result."""
        moved: list[Cell] = []
        last = self.grid_size - 1
        for row, column in self.birds:
            step_row, step_column = self._rng.choice([-1, 0, 1], size=2)
            moved.append(
                (
                    min(max(row + int(step_row), 0), last),
                    min(max(column + int(step_column), 0), last),
                )
            )
        self.birds = moved
        self.bird_history.append(moved)
        self.occupied = self._occupancy()
