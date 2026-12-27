"""Builds one scenario, plans a path through it and records how it would be flown."""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np

from drone_planner.agent import DroneAgent
from drone_planner.config import Cell, SimulationConfig
from drone_planner.environment import DroneEnvironment
from drone_planner.heuristics import chebyshev, manhattan
from drone_planner.obstacle_filter import ObstacleFilter
from drone_planner.search import SearchResult, find_path


@dataclass(frozen=True)
class Frame:
    """What the replay shows at one step of the path."""

    drone: Cell
    birds: list[Cell]
    particles: np.ndarray = field(repr=False)


@dataclass(frozen=True)
class SimulationResult:
    """One finished run, with everything needed to measure or draw it."""

    config: SimulationConfig
    sensing_range: int
    agent: DroneAgent
    environment: DroneEnvironment = field(repr=False)
    search: SearchResult
    frames: list[Frame] = field(repr=False)

    @property
    def path(self) -> list[Cell] | None:
        """The planned path, or ``None`` if none was found."""
        return self.search.path

    @property
    def bird_encounters(self) -> int:
        """Number of replay steps at which the drone shares a cell with a bird."""
        return sum(frame.drone in frame.birds for frame in self.frames)


def run_simulation(config: SimulationConfig) -> SimulationResult:
    """Run one simulation. The same configuration always gives the same result.

    Raises:
        ValueError: If a supplied start or goal is off the grid or on an obstacle, or
            if the obstacles do not fit on the grid.
    """
    # RandomState is NumPy's legacy generator. It is used because it repeats the exact
    # number stream of the original code, which called ``np.random`` directly.
    rng = np.random.RandomState(config.seed)
    grid_size = config.grid_size
    if grid_size is None:
        grid_size = int(rng.randint(*config.grid_size_range))
    sensing_range = config.sensing_range
    drawn_range = int(rng.randint(*config.sensing_range_range))
    if sensing_range is None:
        sensing_range = drawn_range
    for name, cell in (("start", config.start), ("goal", config.goal)):
        if cell is not None and not (0 <= cell[0] < grid_size and 0 <= cell[1] < grid_size):
            raise ValueError(f"{name} {cell} is outside the {grid_size}x{grid_size} grid")

    if config.rules.place_on_free_cells:
        environment = _build_environment(config, grid_size, rng)
        start, goal = _choose_free_endpoints(config, environment, rng)
    else:
        start, goal = _choose_original_endpoints(config, grid_size, rng)
        environment = _build_environment(config, grid_size, rng)

    agent = DroneAgent(start, goal, grid_size, config.rules.allow_border_cells)
    obstacle_filter = None
    if config.obstacle_filter.enabled:
        obstacle_filter = ObstacleFilter(sensing_range, rng, config.obstacle_filter)
    heuristic = chebyshev if config.rules.admissible_heuristic else manhattan
    search = find_path(agent, environment, obstacle_filter, heuristic)
    frames = _replay(search, environment, config.rules.flight_timeline)
    return SimulationResult(config, sensing_range, agent, environment, search, frames)


def _build_environment(
    config: SimulationConfig, grid_size: int, rng: np.random.RandomState
) -> DroneEnvironment:
    return DroneEnvironment(grid_size, rng, config.environment, config.rules.separate_houses)


def _choose_original_endpoints(
    config: SimulationConfig, grid_size: int, rng: np.random.RandomState
) -> tuple[Cell, Cell]:
    """Pick the start and goal before the map exists, as the original did."""
    start, goal = config.start, config.goal
    if start is not None and goal is not None:
        warnings.warn(
            "The original rules ignore the start and goal when both are supplied. "
            "Use the corrected rules to set both.",
            stacklevel=3,
        )
        start = goal = None

    def draw() -> Cell:
        row, column = rng.randint(0, grid_size, size=2, dtype=np.int32)
        return int(row), int(column)

    return start if start is not None else draw(), goal if goal is not None else draw()


def _choose_free_endpoints(
    config: SimulationConfig, environment: DroneEnvironment, rng: np.random.RandomState
) -> tuple[Cell, Cell]:
    """Pick a start and a different goal from the cells without a house or tree."""
    for name, cell in (("start", config.start), ("goal", config.goal)):
        if cell is not None and cell in environment.static_obstacles:
            raise ValueError(f"{name} {cell} is on a house or tree. Use another cell or seed.")

    def draw(taken: Cell | None) -> Cell:
        options = [cell for cell in environment.free_cells() if cell != taken]
        if not options:
            raise ValueError("The grid has no free cell left for the start and goal.")
        return options[rng.randint(len(options))]

    start = config.start if config.start is not None else draw(config.goal)
    goal = config.goal if config.goal is not None else draw(start)
    return start, goal


def _replay(
    search: SearchResult, environment: DroneEnvironment, flight_timeline: bool
) -> list[Frame]:
    """Pair every step of the path with bird and particle positions.

    With ``flight_timeline``, the birds carry on from where they are when planning
    ends and move once per flight step. Each step shows the particles from when the
    planner accepted that cell.

    Without it, step ``k`` shows the birds after ``k`` search steps and the ``k``-th
    recorded particle cloud, as in the original. Those moments have no connection
    with when the drone would be there.
    """
    if search.path is None:
        return []
    nothing = np.empty((0, 2), dtype=np.int64)
    frames = []
    for step, cell in enumerate(search.path):
        if flight_timeline:
            if step > 0:
                environment.move_birds()
            birds = environment.birds
            particles = search.particles_at.get(cell, nothing)
        else:
            birds = environment.bird_history[step]
            history = search.particle_history
            particles = history[step] if step < len(history) else nothing
        frames.append(Frame(cell, birds, particles))
    return frames
