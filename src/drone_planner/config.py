"""Settings for a simulation. Every number that shapes a run lives here."""

from __future__ import annotations

from dataclasses import dataclass

Cell = tuple[int, int]
"""A grid cell as ``(row, column)``."""

HalfOpenRange = tuple[int, int]
"""``(low, high)`` with ``high`` excluded, as in ``range`` and NumPy's ``randint``."""


@dataclass(frozen=True)
class Rules:
    """Switches between the original behaviour and each bug fix.

    Every flag defaults to the original behaviour. They are separate so that an
    experiment can measure the effect of one fix at a time.

    Attributes:
        allow_border_cells: Let the drone enter row 0 and column 0.
        place_on_free_cells: Draw the start and goal from cells without a house or
            tree (and make them different), and honour both when both are supplied.
        admissible_heuristic: Use Chebyshev instead of Manhattan distance.
        separate_houses: Keep houses off roads and off each other.
        flight_timeline: Move the birds once per flight step when replaying a path.
    """

    allow_border_cells: bool = False
    place_on_free_cells: bool = False
    admissible_heuristic: bool = False
    separate_houses: bool = False
    flight_timeline: bool = False


ORIGINAL_RULES = Rules()
CORRECTED_RULES = Rules(
    allow_border_cells=True,
    place_on_free_cells=True,
    admissible_heuristic=True,
    separate_houses=True,
    flight_timeline=True,
)


@dataclass(frozen=True)
class ObstacleCounts:
    """How many obstacles to draw for one size class of grid.

    The tree and bird loops place one more item than the number drawn. That comes
    from the original code and is kept because it affects every result.
    """

    houses: HalfOpenRange
    trees: HalfOpenRange
    birds: HalfOpenRange


@dataclass(frozen=True)
class EnvironmentConfig:
    """Parameters of the random map."""

    road_probability: float = 0.2
    house_side: HalfOpenRange = (2, 5)
    large_grid_from: int = 20
    small_grid: ObstacleCounts = ObstacleCounts(houses=(5, 8), trees=(5, 8), birds=(2, 5))
    large_grid: ObstacleCounts = ObstacleCounts(houses=(10, 20), trees=(10, 15), birds=(5, 10))

    def counts_for(self, grid_size: int) -> ObstacleCounts:
        """Return the obstacle counts used for a grid of this size."""
        return self.small_grid if grid_size < self.large_grid_from else self.large_grid


@dataclass(frozen=True)
class FilterConfig:
    """Parameters of the particle-based obstacle check."""

    enabled: bool = True
    num_particles: int = 100
    threshold: float = 0.5


@dataclass(frozen=True)
class SimulationConfig:
    """Everything needed to reproduce one run.

    Leave ``grid_size``, ``sensing_range``, ``start`` or ``goal`` as ``None`` to draw
    them at random from the seed.
    """

    seed: int = 0
    grid_size: int | None = None
    sensing_range: int | None = None
    start: Cell | None = None
    goal: Cell | None = None
    grid_size_range: HalfOpenRange = (10, 30)
    sensing_range_range: HalfOpenRange = (2, 9)
    rules: Rules = ORIGINAL_RULES
    environment: EnvironmentConfig = EnvironmentConfig()
    obstacle_filter: FilterConfig = FilterConfig()

    def __post_init__(self) -> None:
        if self.seed < 0:
            raise ValueError(f"seed must be 0 or greater, got {self.seed}")
        if self.grid_size is not None and self.grid_size < 2:
            raise ValueError(f"grid_size must be at least 2, got {self.grid_size}")
        if self.sensing_range is not None and self.sensing_range < 1:
            raise ValueError(f"sensing_range must be at least 1, got {self.sensing_range}")
        if self.obstacle_filter.num_particles < 1:
            raise ValueError("num_particles must be at least 1")
        if not 0.0 <= self.obstacle_filter.threshold <= 1.0:
            raise ValueError("threshold must be between 0 and 1")
