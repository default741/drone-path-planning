"""Create the figures in ``docs/figures`` from real runs and the saved results.

Run it from the project folder, after ``drone-planner experiment``.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

from drone_planner import CORRECTED_RULES, SimulationConfig, run_simulation  # noqa: E402
from drone_planner.experiments import (  # noqa: E402
    FILTER_BLOCKED,
    FOUND,
    GOAL_ON_BORDER,
    GOAL_ON_OBSTACLE,
    WALLED_OFF,
    wilson_interval,
)
from drone_planner.visualization import save_flight  # noqa: E402

FIGURES = Path("docs/figures")
SUMMARY = Path("experiments/results/summary.json")
FLIGHT_SEED = 84
DRIFT_STEP = 7  # a step at which the particle cloud is far from the drone

INK, MUTED, HAIRLINE = "#191919", "#666666", "#e4e4e0"
OUTCOMES = {
    FOUND: ("Path found", "#257de0"),
    GOAL_ON_OBSTACLE: ("Goal on a house or tree", "#f47230"),
    GOAL_ON_BORDER: ("Goal in row or column 0", "#00b894"),
    WALLED_OFF: ("Walled off", "#f2a600"),
    FILTER_BLOCKED: ("Blocked by the obstacle check", "#ee7fac"),
}
RULE_ROWS = {
    "original": "Original rules",
    "fix_heuristic": "+ heuristic fix only",
    "fix_border_cells": "+ border fix only",
    "fix_houses": "+ house fix only",
    "fix_placement": "+ placement fix only",
    "corrected": "All fixes (corrected)",
}


def _style(ax: plt.Axes) -> None:
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(HAIRLINE)
    ax.tick_params(length=0, colors=MUTED)
    ax.grid(axis="x", color=HAIRLINE, linewidth=0.8)
    ax.set_axisbelow(True)


def outcomes_figure(summary: dict) -> None:
    """Show how each rule change shifts the outcomes of 1,000 runs."""
    figure, ax = plt.subplots(figsize=(8.6, 4.1), layout="constrained")
    for position, name in enumerate(RULE_ROWS):
        left = 0
        for outcome, (_, colour) in OUTCOMES.items():
            count = summary[name]["outcomes"].get(outcome, 0)
            ax.barh(
                position, count, left=left, height=0.52, color=colour, edgecolor="white", lw=1.5
            )
            if outcome == FOUND:
                ax.text(14, position, f"{count:,}", color="white", va="center", weight="bold")
            left += count
    ax.set_yticks(range(len(RULE_ROWS)), RULE_ROWS.values(), color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 1000)
    ax.set_xlabel("Runs (seeds 0 to 999)", color=MUTED)
    _style(ax)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=colour, label=label)
        for label, colour in OUTCOMES.values()
    ]
    figure.legend(handles=handles, loc="outside upper left", ncols=3, frameon=False, labelcolor=INK)
    figure.savefig(FIGURES / "outcomes.png", dpi=170)
    plt.close(figure)


def bird_figure(summary: dict) -> None:
    """Compare how often paths meet a bird with the obstacle check on and off."""
    figure, ax = plt.subplots(figsize=(8, 2.7), layout="constrained")
    ticks = []
    for group, rules in enumerate(("original", "corrected")):
        for offset, (suffix, label, colour) in enumerate(
            (("", "Check on", "#257de0"), ("_no_filter", "Check off", "#f47230"))
        ):
            row = summary[f"bird_check_{rules}{suffix}"]
            met, found = row["paths_meeting_a_bird"], row["found"]
            low, high = wilson_interval(met, found)
            y = group * 1.2 + offset * 0.42
            ax.plot([100 * low, 100 * high], [y, y], color=colour, lw=2, solid_capstyle="round")
            ax.scatter(
                100 * met / found,
                y,
                s=70,
                color=colour,
                edgecolor="white",
                lw=1.5,
                zorder=3,
                label=label if group == 0 else None,
            )
            ax.text(100 * high + 0.25, y, f"{met / found:.1%}", va="center", color=INK)
        ticks.append(group * 1.2 + 0.21)
    ax.set_yticks(ticks, ["Original rules", "Corrected rules"], color=INK)
    ax.set_ylim(1.9, -0.35)
    ax.set_xlim(0, 20)
    ax.set_xticks(range(0, 21, 5))
    ax.xaxis.set_major_formatter("{x:.0f}%")
    ax.set_xlabel("Found paths that share a cell with a bird in the replay", color=MUTED)
    _style(ax)
    figure.legend(loc="outside upper left", ncols=2, frameon=False, labelcolor=INK)
    figure.savefig(FIGURES / "bird_meetings.png", dpi=170)
    plt.close(figure)


def main() -> None:
    """Write every figure."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "DejaVu Sans"
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    outcomes_figure(summary)
    bird_figure(summary)
    flight = SimulationConfig(seed=FLIGHT_SEED, rules=CORRECTED_RULES)
    save_flight(run_simulation(flight), FIGURES / "flight.gif")
    save_flight(run_simulation(flight), FIGURES / "plan.png")
    with Image.open(FIGURES / "flight.gif") as flight_gif:
        flight_gif.seek(DRIFT_STEP)
        flight_gif.convert("RGB").save(FIGURES / "particle_drift.png")
    print(f"Figures written to {FIGURES}")


if __name__ == "__main__":
    main()
