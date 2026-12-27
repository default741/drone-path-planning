"""Record what the original course code does, as a fixture for the regression tests.

The script imports the *original* modules, so point it at a checkout of the last commit
before the refactor::

    git worktree add ../original fc0ca01
    python tools/record_original_baseline.py ../original tests/data/original_baseline.json

It repeats the steps of the original ``main()`` for each seed. Nothing in the original
is changed.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path


def cells(positions) -> list[list[int]]:
    """Convert NumPy positions to plain lists of integers."""
    return [[int(row), int(column)] for row, column in positions]


def digest(frames) -> str:
    """Return a short fingerprint of a list of position lists."""
    return hashlib.sha256(json.dumps(frames).encode()).hexdigest()[:16]


def record(original: str, seed: int) -> dict:
    """Run the original planner for one seed."""
    os.chdir(original)
    if original not in sys.path:
        sys.path.insert(0, original)
    import numpy as np
    from src.drone_agent import DroneAgent
    from src.drone_environment import DroneEnvironment
    from src.filters import ParticleFilter
    from src.path_searching import DynamicAStar
    from src.utils import Utils

    np.random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        grid_size = np.random.randint(low=10, high=30)
        sensing_range = np.random.randint(low=2, high=9)
        agent = DroneAgent(grid_size=grid_size, sensing_range=sensing_range)
        environment = DroneEnvironment(
            grid_size=grid_size,
            drone_initial_position=agent.get_initial_position(),
            goal_position=agent.get_goal_position(),
        )
        path = DynamicAStar(
            drone_agent=agent,
            environment=environment,
            particle_filter=ParticleFilter(sensing_range=sensing_range),
            heuristic_function=Utils.manhattan_heuristic,
        ).compute_drone_path()
    steps = len(path) if path else 0
    return {
        "seed": seed,
        "grid_size": int(grid_size),
        "sensing_range": int(sensing_range),
        "start": cells([agent.get_initial_position()])[0],
        "goal": cells([agent.get_goal_position()])[0],
        "path": cells(path) if path else None,
        "bird_history": digest([cells(b) for b in environment.dynamic_obstacles_history]),
        "shown_particles": digest([cells(p) for p in environment.particles_history[:steps]]),
    }


def main() -> None:
    """Record the requested number of seeds in parallel."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("original", type=Path, help="checkout of the original code")
    parser.add_argument("output", type=Path)
    parser.add_argument("--runs", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    args = parser.parse_args()
    job = partial(record, str(args.original.resolve()))
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(job, range(args.runs)))
    lines = ",\n".join(json.dumps(row, separators=(",", ":")) for row in rows)
    args.output.write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(f"{sum(row['path'] is not None for row in rows)} of {len(rows)} runs found a path")


if __name__ == "__main__":
    main()
