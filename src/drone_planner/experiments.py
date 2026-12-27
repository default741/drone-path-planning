"""Runs many seeded simulations and summarises them."""

from __future__ import annotations

import math
import tomllib
from collections import Counter, deque
from collections.abc import Collection
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any

from drone_planner.agent import DroneAgent
from drone_planner.config import CORRECTED_RULES, ORIGINAL_RULES, Cell, Rules, SimulationConfig
from drone_planner.simulation import SimulationResult, run_simulation

RULE_SETS: dict[str, Rules] = {"original": ORIGINAL_RULES, "corrected": CORRECTED_RULES}

FOUND = "path found"
GOAL_ON_OBSTACLE = "goal on a house or tree"
GOAL_ON_BORDER = "goal in row or column 0"
WALLED_OFF = "walled off"
FILTER_BLOCKED = "blocked by the filter"


@dataclass(frozen=True)
class Experiment:
    """A named configuration to run over a range of seeds."""

    name: str
    config: SimulationConfig
    runs: int = 1000
    first_seed: int = 0


@dataclass(frozen=True)
class RunRecord:
    """The measurements kept from one run."""

    seed: int
    grid_size: int
    outcome: str
    path_length: int | None
    shortest_length: int | None
    bird_encounters: int
    expansions: int
    flagged_with_bird: int
    flagged_without_bird: int
    passed_with_bird: int
    passed_without_bird: int


def load_experiments(path: Path) -> list[Experiment]:
    """Read experiments from a TOML file.

    Each table is one experiment. ``rules`` names the starting rule set, ``override``
    changes single rules, and ``filter`` switches the obstacle filter on or off.

    Raises:
        ValueError: If a key, rule or rule set is unknown.
    """
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [_parse_experiment(name, table) for name, table in data.items()]


def _parse_experiment(name: str, table: dict[str, Any]) -> Experiment:
    unknown = set(table) - {"rules", "override", "filter", "runs", "first_seed"}
    if unknown:
        raise ValueError(f"Experiment '{name}' has unknown settings: {sorted(unknown)}")
    rule_set = table.get("rules", "original")
    if rule_set not in RULE_SETS:
        raise ValueError(f"Experiment '{name}': rules must be one of {sorted(RULE_SETS)}")
    override = table.get("override", {})
    bad_rules = set(override) - {rule.name for rule in fields(Rules)}
    if bad_rules:
        raise ValueError(f"Experiment '{name}' overrides unknown rules: {sorted(bad_rules)}")
    config = SimulationConfig(rules=replace(RULE_SETS[rule_set], **override))
    config = replace(
        config,
        obstacle_filter=replace(config.obstacle_filter, enabled=table.get("filter", True)),
    )
    return Experiment(name, config, table.get("runs", 1000), table.get("first_seed", 0))


def shortest_path_length(agent: DroneAgent, blocked: Collection[Cell]) -> int | None:
    """Return the fewest moves around the static obstacles, by breadth-first search.

    This is the reference for path quality. Birds are ignored. Returns ``None`` if the
    goal cannot be reached.
    """
    distance = {agent.start: 0}
    queue = deque([agent.start])
    while queue:
        cell = queue.popleft()
        if cell == agent.goal:
            return distance[cell]
        for neighbour in agent.next_positions(cell):
            if neighbour not in blocked and neighbour not in distance:
                distance[neighbour] = distance[cell] + 1
                queue.append(neighbour)
    return None


def measure(result: SimulationResult) -> RunRecord:
    """Reduce one run to its measurements."""
    agent, static = result.agent, result.environment.static_obstacles
    shortest = shortest_path_length(agent, static)
    if result.path is not None:
        outcome = FOUND
    elif not agent.allow_border_cells and 0 in agent.goal:
        outcome = GOAL_ON_BORDER
    elif agent.goal in static:
        outcome = GOAL_ON_OBSTACLE
    elif shortest is None:
        outcome = WALLED_OFF
    else:
        outcome = FILTER_BLOCKED
    return RunRecord(
        seed=result.config.seed,
        grid_size=agent.grid_size,
        outcome=outcome,
        path_length=None if result.path is None else len(result.path) - 1,
        shortest_length=shortest,
        bird_encounters=result.bird_encounters,
        expansions=result.search.expansions,
        **asdict(result.search.filter_stats),
    )


def _run_and_measure(config: SimulationConfig) -> RunRecord:
    return measure(run_simulation(config))


def run_experiment(experiment: Experiment, workers: int = 1) -> list[RunRecord]:
    """Run an experiment over its seeds. The number of workers does not affect results."""
    seeds = range(experiment.first_seed, experiment.first_seed + experiment.runs)
    configs = [replace(experiment.config, seed=seed) for seed in seeds]
    if workers <= 1:
        return [_run_and_measure(config) for config in configs]
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(_run_and_measure, configs, chunksize=20))


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Return the Wilson score interval for a proportion (95% by default)."""
    if total == 0:
        raise ValueError("total must be greater than 0")
    share = successes / total
    scale = 1 + z * z / total
    centre = (share + z * z / (2 * total)) / scale
    margin = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / scale
    return centre - margin, centre + margin


def summarise(records: list[RunRecord]) -> dict[str, Any]:
    """Return the headline numbers of an experiment."""
    found = [record for record in records if record.outcome == FOUND]
    low, high = wilson_interval(len(found), len(records))
    flagged_with = sum(record.flagged_with_bird for record in records)
    flagged = flagged_with + sum(record.flagged_without_bird for record in records)
    with_bird = flagged_with + sum(record.passed_with_bird for record in records)
    checks = flagged + sum(r.passed_with_bird + r.passed_without_bird for r in records)
    return {
        "runs": len(records),
        "found": len(found),
        "found_share": round(len(found) / len(records), 4),
        "found_95_interval": [round(low, 4), round(high, 4)],
        "reachable": sum(record.shortest_length is not None for record in records),
        "outcomes": dict(sorted(Counter(record.outcome for record in records).items())),
        "shortest_paths": sum(r.path_length == r.shortest_length for r in found),
        "paths_meeting_a_bird": sum(record.bird_encounters > 0 for record in found),
        "mean_expansions": round(sum(r.expansions for r in records) / len(records), 1),
        "filter": {
            "checks": checks,
            "flagged": flagged,
            "flagged_with_bird": flagged_with,
            "checks_with_bird": with_bird,
            "precision": round(flagged_with / flagged, 4) if flagged else None,
            "recall": round(flagged_with / with_bird, 4) if with_bird else None,
            "bird_share_of_checks": round(with_bird / checks, 4) if checks else None,
        },
    }
