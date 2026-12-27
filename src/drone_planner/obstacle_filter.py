"""A particle-based check for crowded surroundings."""

from __future__ import annotations

import numpy as np

from drone_planner.config import Cell, FilterConfig
from drone_planner.environment import DroneEnvironment


class ObstacleFilter:
    """Estimates how crowded the area around the search is by random sampling.

    This was written as a particle filter, but it is a simplified relative of one.
    The particles have no weights, there is no measurement model and no resampling,
    and occupancy is read from the simulator rather than from a noisy sensor. The
    result is one yes or no for the whole particle cloud. It does not say which cell
    is blocked.
    """

    def __init__(
        self,
        sensing_range: int,
        rng: np.random.RandomState,
        config: FilterConfig | None = None,
    ) -> None:
        self.sensing_range = sensing_range
        self._rng = rng
        self._config = config or FilterConfig()
        self.particles = np.empty((0, 2), dtype=np.int64)

    def update(self, position: Cell, move: Cell, environment: DroneEnvironment) -> None:
        """Shift the particles by a candidate move, and redraw them if too few remain.

        The search calls this once per candidate move. Away from the border the nine
        moves cancel out, so the cloud ends where it began and is left behind as the
        search advances.
        """
        if len(self.particles) == 0:
            self._scatter(position, environment.grid_size)
            return
        # In place on purpose: the original history shares this array with the filter.
        # Callers that need a stable snapshot must copy it.
        self.particles += np.array(move)
        self.particles = self._inside(self.particles, environment.grid_size)
        if len(self.particles) < self._config.num_particles // 2:
            self._scatter(position, environment.grid_size)

    def is_crowded(self, environment: DroneEnvironment) -> bool:
        """Return whether more than the threshold share of particles hit an obstacle."""
        if len(self.particles) == 0:
            return False
        hits = environment.occupied[self.particles[:, 0], self.particles[:, 1]]
        return bool(hits.mean() > self._config.threshold)

    def _scatter(self, position: Cell, grid_size: int) -> None:
        """Draw particles evenly from the square sensing area around ``position``."""
        reach, count = self.sensing_range, self._config.num_particles
        rows = self._rng.randint(-reach, reach + 1, size=count)
        columns = self._rng.randint(-reach, reach + 1, size=count)
        self.particles = self._inside(
            np.column_stack((rows, columns)).astype(np.int64) + np.array(position), grid_size
        )

    @staticmethod
    def _inside(particles: np.ndarray, grid_size: int) -> np.ndarray:
        """Return a copy without the particles that left the grid."""
        keep = ((particles >= 0) & (particles < grid_size)).all(axis=1)
        return particles[keep]
