"""The original rules must repeat the course submission exactly.

``data/original_baseline.json`` was recorded from the unmodified course code with
``tools/record_original_baseline.py``. It covers the scenario, the path, every bird
movement and the particles shown in the replay.
"""

import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from drone_planner import SimulationConfig, run_simulation

BASELINE = json.loads(
    (Path(__file__).parent / "data" / "original_baseline.json").read_text("utf-8")
)


def digest(frames):
    return hashlib.sha256(json.dumps(frames).encode()).hexdigest()[:16]


def as_lists(cells):
    return [[int(row), int(column)] for row, column in cells]


def replayed(seed):
    result = run_simulation(SimulationConfig(seed=seed))
    steps = len(result.path or [])
    return {
        "seed": seed,
        "grid_size": result.agent.grid_size,
        "sensing_range": result.sensing_range,
        "start": list(result.agent.start),
        "goal": list(result.agent.goal),
        "path": as_lists(result.path) if result.path else None,
        "bird_history": digest([as_lists(b) for b in result.environment.bird_history]),
        "shown_particles": digest([as_lists(p) for p in result.search.particle_history[:steps]]),
    }


def test_matches_the_course_submission():
    workers = max(1, (os.cpu_count() or 2) // 2)
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(replayed, [row["seed"] for row in BASELINE], chunksize=20))
    different = [old["seed"] for old, new in zip(BASELINE, rows, strict=True) if old != new]
    assert not different, f"seeds that no longer match: {different}"


def test_baseline_headline_number():
    assert len(BASELINE) == 1000
    assert sum(row["path"] is not None for row in BASELINE) == 584
