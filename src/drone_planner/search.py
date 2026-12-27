"""A* search on a grid whose birds move while the search runs."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

import numpy as np

from drone_planner.agent import DroneAgent
from drone_planner.config import Cell
from drone_planner.environment import DroneEnvironment
from drone_planner.heuristics import Heuristic
from drone_planner.obstacle_filter import ObstacleFilter


@dataclass
class FilterStats:
    """How the filter's answers compare with whether a bird was on the checked cell."""

    flagged_with_bird: int = 0
    flagged_without_bird: int = 0
    passed_with_bird: int = 0
    passed_without_bird: int = 0

    def record(self, flagged: bool, bird_present: bool) -> None:
        """Count one check."""
        name = f"{'flagged' if flagged else 'passed'}_{'with' if bird_present else 'without'}_bird"
        setattr(self, name, getattr(self, name) + 1)


@dataclass
class SearchResult:
    """The outcome of one search.

    Attributes:
        path: Cells from start to goal, or ``None`` if the goal was not reached.
        expansions: Number of cells taken from the frontier, the goal included.
        filter_stats: Accuracy counts for the obstacle filter.
        particle_history: Particle positions after each accepted candidate move.
        particles_at: Particle positions when each cell got its best parent.
    """

    path: list[Cell] | None
    expansions: int
    filter_stats: FilterStats
    particle_history: list[np.ndarray] = field(repr=False)
    particles_at: dict[Cell, np.ndarray] = field(repr=False)


def find_path(
    agent: DroneAgent,
    environment: DroneEnvironment,
    obstacle_filter: ObstacleFilter | None,
    heuristic: Heuristic,
) -> SearchResult:
    """Search for a path from the agent's start to its goal with A*.

    The project called this algorithm "Dynamic A*". It is not Stentz's D*, which
    repairs an existing plan when costs change. This is one A* search, and the birds
    move once after each expanded cell. The complete path is known before the drone
    leaves.

    Pass ``None`` as the filter to ignore birds. Houses and trees always block.
    """
    start, goal = agent.start, agent.goal
    frontier: list[tuple[int, Cell]] = [(0, start)]
    parent: dict[Cell, Cell] = {}
    cost = {start: 0}
    stats = FilterStats()
    particle_history: list[np.ndarray] = []
    particles_at: dict[Cell, np.ndarray] = {}
    expansions = 0

    while frontier:
        _, current = heapq.heappop(frontier)
        expansions += 1
        if current == goal:
            path = _walk_back(parent, goal)
            return SearchResult(path, expansions, stats, particle_history, particles_at)

        birds = set(environment.birds)
        for neighbour in agent.next_positions(current):
            if obstacle_filter is not None:
                move = (neighbour[0] - current[0], neighbour[1] - current[1])
                obstacle_filter.update(current, move, environment)
            if neighbour in environment.static_obstacles:
                continue
            flagged = obstacle_filter is not None and obstacle_filter.is_crowded(environment)
            stats.record(flagged, neighbour in birds)
            if flagged:
                continue

            if obstacle_filter is not None:
                particle_history.append(obstacle_filter.particles)
            new_cost = cost[current] + 1
            if neighbour not in cost or new_cost < cost[neighbour]:
                parent[neighbour] = current
                cost[neighbour] = new_cost
                heapq.heappush(frontier, (new_cost + heuristic(neighbour, goal), neighbour))
                if obstacle_filter is not None:
                    particles_at[neighbour] = obstacle_filter.particles.copy()

        environment.move_birds()

    return SearchResult(None, expansions, stats, particle_history, particles_at)


def _walk_back(parent: dict[Cell, Cell], cell: Cell) -> list[Cell]:
    """Follow the parents from ``cell`` back to the start and return the path."""
    path = [cell]
    while cell in parent:
        cell = parent[cell]
        path.append(cell)
    return path[::-1]
