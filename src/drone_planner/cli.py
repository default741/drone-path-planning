"""Command line interface: ``drone-planner run`` and ``drone-planner experiment``."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from drone_planner.config import Cell, FilterConfig, SimulationConfig
from drone_planner.experiments import RULE_SETS, load_experiments, run_experiment, summarise
from drone_planner.simulation import run_simulation


def _cell(text: str) -> Cell:
    """Parse ``ROW,COLUMN``."""
    try:
        row, column = (int(part) for part in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not ROW,COLUMN, for example 2,7") from None
    return row, column


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        prog="drone-planner", description="Plan a drone's path on a simulated 2-D grid."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="plan one path and show or save it")
    run.add_argument("--seed", type=int, default=0, help="random seed (default: 0)")
    run.add_argument("--rules", choices=sorted(RULE_SETS), default="original")
    run.add_argument("--grid-size", type=int, help="cells per side (default: random)")
    run.add_argument("--sensing-range", type=int, help="particle reach in cells (default: random)")
    run.add_argument("--start", type=_cell, metavar="ROW,COLUMN")
    run.add_argument("--goal", type=_cell, metavar="ROW,COLUMN")
    run.add_argument("--no-filter", action="store_true", help="switch the obstacle filter off")
    run.add_argument("--save", type=Path, metavar="FILE", help="write a .gif, .png, .svg or .pdf")
    run.add_argument("--no-show", action="store_true", help="do not open a window")
    run.set_defaults(handler=_run)

    experiment = commands.add_parser("experiment", help="run seeded experiments from a TOML file")
    experiment.add_argument("file", type=Path)
    experiment.add_argument("--output", type=Path, default=Path("experiments/results"))
    experiment.add_argument("--only", nargs="+", metavar="NAME", help="run only these experiments")
    experiment.add_argument(
        "--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="parallel processes"
    )
    experiment.set_defaults(handler=_experiment)
    return parser


def _run(args: argparse.Namespace) -> int:
    config = SimulationConfig(
        seed=args.seed,
        grid_size=args.grid_size,
        sensing_range=args.sensing_range,
        start=args.start,
        goal=args.goal,
        rules=RULE_SETS[args.rules],
        obstacle_filter=FilterConfig(enabled=not args.no_filter),
    )
    result = run_simulation(config)
    agent = result.agent
    print(f"Grid {agent.grid_size}x{agent.grid_size}, seed {args.seed}, {args.rules} rules")
    print(f"Start {agent.start}, goal {agent.goal}, {result.search.expansions} cells expanded")
    if result.path is None:
        print("No path found")
        return 1
    print(f"Path found with {len(result.path) - 1} moves: {result.path}")
    print(f"Replay steps that share a cell with a bird: {result.bird_encounters}")
    if args.save or not args.no_show:
        # Imported late so that batch runs do not pay for loading Matplotlib.
        from drone_planner import visualization

        if args.save:
            visualization.save_flight(result, args.save)
            print(f"Saved {args.save}")
        if not args.no_show:
            animation = visualization.animate_flight(result)  # noqa: F841 - keeps it alive
            visualization.plt.show()
    return 0


def _experiment(args: argparse.Namespace) -> int:
    experiments = load_experiments(args.file)
    if args.only:
        missing = set(args.only) - {experiment.name for experiment in experiments}
        if missing:
            raise ValueError(f"No such experiment in {args.file}: {sorted(missing)}")
        experiments = [item for item in experiments if item.name in args.only]
    args.output.mkdir(parents=True, exist_ok=True)
    summary_file = args.output / "summary.json"
    summaries = json.loads(summary_file.read_text("utf-8")) if summary_file.exists() else {}
    for experiment in experiments:
        records = run_experiment(experiment, args.workers)
        with (args.output / f"{experiment.name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(asdict(records[0])), lineterminator="\n")
            writer.writeheader()
            writer.writerows(asdict(record) for record in records)
        summary = summaries[experiment.name] = summarise(records)
        low, high = summary["found_95_interval"]
        print(
            f"{experiment.name}: {summary['found']} of {summary['runs']} found "
            f"({summary['found_share']:.1%}, 95% interval {low:.1%} to {high:.1%})"
        )
    summary_file.write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Results written to {args.output}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line interface and return the exit code."""
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
