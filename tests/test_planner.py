"""Unit tests for the planning logic."""

from dataclasses import replace

import numpy as np
import pytest

from drone_planner import CORRECTED_RULES, SimulationConfig, run_simulation
from drone_planner.agent import DroneAgent
from drone_planner.config import FilterConfig
from drone_planner.environment import DroneEnvironment
from drone_planner.experiments import shortest_path_length
from drone_planner.heuristics import chebyshev, manhattan
from drone_planner.obstacle_filter import ObstacleFilter
from drone_planner.search import find_path


class FixedWorld:
    """A hand-made map with the same interface the search uses."""

    def __init__(self, size, blocked=(), birds=()):
        self.grid_size = size
        self.static_obstacles = frozenset(blocked)
        self.birds = list(birds)
        self.moves = 0
        self.occupied = np.zeros((size, size), dtype=bool)
        for cell in [*blocked, *birds]:
            self.occupied[cell] = True

    def move_birds(self):
        self.moves += 1


def corrected(seed, **changes):
    return run_simulation(SimulationConfig(seed=seed, rules=CORRECTED_RULES, **changes))


# Moves and heuristics


def test_drone_has_eight_moves_and_can_hover():
    cells = DroneAgent((3, 3), (5, 5), grid_size=8).next_positions((3, 3))
    assert len(cells) == 9
    assert (3, 3) in cells


def test_border_cells_are_only_reachable_with_the_fix():
    original = DroneAgent((1, 1), (5, 5), grid_size=8)
    fixed = replace(original, allow_border_cells=True)
    assert all(0 not in cell for cell in original.next_positions((1, 1)))
    assert (0, 0) in fixed.next_positions((1, 1))
    assert len(fixed.next_positions((0, 0))) == 4


def test_heuristics():
    assert manhattan((1, 1), (4, 5)) == 7
    assert chebyshev((1, 1), (4, 5)) == 4


# Search


def test_path_on_an_empty_grid_is_a_straight_diagonal():
    agent = DroneAgent((0, 0), (4, 4), 5, allow_border_cells=True)
    result = find_path(agent, FixedWorld(5), None, chebyshev)
    assert result.path == [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)]


def test_path_goes_around_a_wall_through_the_gap():
    wall = [(2, column) for column in range(5) if column != 4]
    agent = DroneAgent((0, 0), (4, 0), 5, allow_border_cells=True)
    result = find_path(agent, FixedWorld(5, wall), None, chebyshev)
    assert (2, 4) in result.path
    assert len(result.path) - 1 == shortest_path_length(agent, wall) == 8


def test_enclosed_goal_gives_no_path():
    wall = [(3, 3), (3, 4), (4, 3)]
    agent = DroneAgent((0, 0), (4, 4), 5, allow_border_cells=True)
    result = find_path(agent, FixedWorld(5, wall), None, chebyshev)
    assert result.path is None
    assert shortest_path_length(agent, wall) is None


def test_start_equal_to_goal_is_a_path_of_one_cell():
    agent = DroneAgent((2, 2), (2, 2), 5)
    assert find_path(agent, FixedWorld(5), None, manhattan).path == [(2, 2)]


def test_birds_move_once_per_expanded_cell_before_the_goal():
    world = FixedWorld(5)
    agent = DroneAgent((0, 0), (4, 4), 5, allow_border_cells=True)
    result = find_path(agent, world, None, chebyshev)
    assert world.moves == result.expansions - 1


# Obstacle filter


def make_filter(particles, **settings):
    checker = ObstacleFilter(2, np.random.RandomState(0), FilterConfig(**settings))
    checker.particles = np.array(particles, dtype=np.int64)
    return checker


def test_filter_needs_more_than_half_of_the_particles_on_obstacles():
    world = FixedWorld(5, blocked=[(0, 0)], birds=[(1, 1)])
    assert not make_filter([(0, 0), (3, 3)]).is_crowded(world)
    assert make_filter([(0, 0), (1, 1), (3, 3)]).is_crowded(world)


def test_filter_without_particles_reports_clear():
    checker = ObstacleFilter(2, np.random.RandomState(0))
    assert not checker.is_crowded(FixedWorld(5, blocked=[(0, 0)]))


def test_new_particles_stay_in_range_and_on_the_grid():
    checker = ObstacleFilter(2, np.random.RandomState(0))
    checker.update((1, 1), (0, 0), FixedWorld(10))
    assert 0 < len(checker.particles) <= 100
    assert checker.particles.min() >= 0
    assert checker.particles.max() <= 3


def test_particles_shift_with_the_move_and_leave_at_the_edge():
    checker = make_filter([(1, 1), (4, 4)], num_particles=2)
    checker.update((1, 1), (1, 0), FixedWorld(5))
    assert checker.particles.tolist() == [[2, 1]]


# Environment


@pytest.mark.parametrize("seed", range(20))
def test_trees_avoid_roads_and_houses(seed):
    world = DroneEnvironment(15, np.random.RandomState(seed))
    assert not world.trees & (world.roads | world.houses)


@pytest.mark.parametrize("seed", range(20))
def test_separate_houses_stay_off_roads(seed):
    world = DroneEnvironment(25, np.random.RandomState(seed), separate_houses=True)
    assert not world.houses & world.roads


def test_birds_move_at_most_one_cell_and_stay_on_the_grid():
    world = DroneEnvironment(10, np.random.RandomState(1))
    for _ in range(50):
        world.move_birds()
    for before, after in zip(world.bird_history, world.bird_history[1:], strict=False):
        for old, new in zip(before, after, strict=True):
            assert chebyshev(old, new) <= 1
            assert world.is_inside(new)


def test_grid_without_room_is_rejected_instead_of_looping():
    with pytest.raises(ValueError, match="free cells"):
        DroneEnvironment(2, np.random.RandomState(0))


# Complete runs


def test_same_seed_gives_the_same_result():
    first, second = corrected(12), corrected(12)
    assert first.path == second.path
    assert first.environment.bird_history == second.environment.bird_history


@pytest.mark.parametrize("seed", range(40))
def test_corrected_runs_are_valid(seed):
    result = corrected(seed)
    agent, static = result.agent, result.environment.static_obstacles
    assert agent.start != agent.goal
    assert not {agent.start, agent.goal} & static
    if result.path is not None:
        assert result.path[0] == agent.start
        assert result.path[-1] == agent.goal
        assert not set(result.path) & static
        assert all(chebyshev(a, b) == 1 for a, b in zip(result.path, result.path[1:], strict=False))


@pytest.mark.parametrize("seed", range(40))
def test_corrected_paths_are_shortest_without_the_filter(seed):
    result = corrected(seed, obstacle_filter=FilterConfig(enabled=False))
    shortest = shortest_path_length(result.agent, result.environment.static_obstacles)
    assert (None if result.path is None else len(result.path) - 1) == shortest


def test_corrected_replay_moves_birds_once_per_flight_step():
    result = corrected(4)
    assert len(result.frames) == len(result.path)
    for before, after in zip(result.frames, result.frames[1:], strict=False):
        assert all(chebyshev(a, b) <= 1 for a, b in zip(before.birds, after.birds, strict=True))


def test_original_rules_warn_that_both_endpoints_are_ignored():
    with pytest.warns(UserWarning, match="ignore the start and goal"):
        result = run_simulation(SimulationConfig(seed=3, grid_size=20, start=(2, 2), goal=(17, 17)))
    assert (result.agent.start, result.agent.goal) != ((2, 2), (17, 17))


def test_corrected_rules_use_both_endpoints():
    world = corrected(3, grid_size=20).environment
    start, *_, goal = world.free_cells()
    result = corrected(3, grid_size=20, start=start, goal=goal)
    assert (result.agent.start, result.agent.goal) == (start, goal)


def test_bad_endpoints_are_rejected():
    with pytest.raises(ValueError, match="outside"):
        corrected(3, grid_size=20, start=(20, 0))
    blocked = min(corrected(3, grid_size=20).environment.static_obstacles)
    with pytest.raises(ValueError, match="house or tree"):
        corrected(3, grid_size=20, goal=blocked)


@pytest.mark.parametrize(
    "settings",
    [
        {"seed": -1},
        {"grid_size": 1},
        {"sensing_range": 0},
        {"obstacle_filter": FilterConfig(num_particles=0)},
        {"obstacle_filter": FilterConfig(threshold=1.5)},
    ],
)
def test_bad_settings_are_rejected(settings):
    with pytest.raises(ValueError):
        SimulationConfig(**settings)
