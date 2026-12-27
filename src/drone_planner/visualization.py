"""Draws maps and flight replays with Matplotlib.

All symbols are drawn from basic shapes, so the project needs no image files.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon, Rectangle

from drone_planner.config import Cell
from drone_planner.simulation import SimulationResult

GROUND, ROAD, GRID = "#f7f7f5", "#dcdcd8", "#ffffff"
HOUSE, ROOF, TREE, TRUNK = "#9a9a95", "#5f5f5b", "#008a17", "#7a5a3a"
BIRD, DRONE, GOAL, PARTICLE = "#f47230", "#257de0", "#191919", "#6a4ce2"


def _draw_house(ax: Axes, x: float, y: float) -> None:
    ax.add_patch(Rectangle((x + 0.18, y + 0.12), 0.64, 0.42, color=HOUSE, zorder=2))
    roof = [(x + 0.08, y + 0.54), (x + 0.5, y + 0.9), (x + 0.92, y + 0.54)]
    ax.add_patch(Polygon(roof, color=ROOF, zorder=2))


def _draw_tree(ax: Axes, x: float, y: float) -> None:
    ax.add_patch(Rectangle((x + 0.44, y + 0.08), 0.12, 0.3, color=TRUNK, zorder=2))
    crown = [(x + 0.15, y + 0.32), (x + 0.5, y + 0.94), (x + 0.85, y + 0.32)]
    ax.add_patch(Polygon(crown, color=TREE, zorder=2))


def _draw_map(ax: Axes, result: SimulationResult) -> None:
    """Draw everything that does not move. Rows go up and columns go right."""
    size = result.agent.grid_size
    environment = result.environment
    ax.set(xlim=(0, size), ylim=(0, size), aspect="equal", facecolor=GROUND)
    ax.set_xlabel("column")
    ax.set_ylabel("row")
    ax.set_xticks(range(0, size + 1, 5))
    ax.set_yticks(range(0, size + 1, 5))
    for side in ax.spines.values():
        side.set_color(ROAD)
    for line in range(size + 1):
        ax.axhline(line, color=GRID, linewidth=0.6, zorder=1)
        ax.axvline(line, color=GRID, linewidth=0.6, zorder=1)
    for row, column in environment.roads:
        ax.add_patch(Rectangle((column, row), 1, 1, color=ROAD, zorder=0.5))
    for row, column in environment.houses:
        _draw_house(ax, column, row)
    for row, column in environment.trees:
        _draw_tree(ax, column, row)
    goal_row, goal_column = result.agent.goal
    centre = (goal_column + 0.5, goal_row + 0.5)
    ax.add_patch(Circle(centre, 0.4, fill=False, color=GOAL, linewidth=1.8, zorder=4))
    ax.add_patch(Circle(centre, 0.14, color=GOAL, zorder=4))


def _centres(cells: list[Cell]) -> tuple[list[float], list[float]]:
    """Return x and y coordinates of the cell centres."""
    return [column + 0.5 for _, column in cells], [row + 0.5 for row, _ in cells]


def _marker(marker: str, colour: str, label: str, size: float = 8) -> Line2D:
    return Line2D(
        [], [], marker=marker, color=colour, label=label, linestyle="none", markersize=size
    )


def _add_legend(ax: Axes, with_particles: bool) -> None:
    handles = [
        _marker("X", DRONE, "Drone"),
        Line2D([], [], color=DRONE, linewidth=2, label="Path"),
        _marker("o", GOAL, "Goal"),
        _marker("v", BIRD, "Bird"),
        _marker("s", ROOF, "House"),
        _marker("^", TREE, "Tree"),
        _marker("s", ROAD, "Road"),
    ]
    if with_particles:
        handles.append(_marker(".", PARTICLE, "Particle"))
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)


def _require_path(result: SimulationResult) -> list[Cell]:
    if result.path is None:
        raise ValueError(f"Seed {result.config.seed} found no path, so there is no flight to draw.")
    return result.path


def draw_plan(result: SimulationResult) -> Figure:
    """Draw the map with the complete path and the birds at departure."""
    path = _require_path(result)
    figure, ax = plt.subplots(figsize=(8, 6), layout="constrained")
    _draw_map(ax, result)
    ax.plot(*_centres(path), color=DRONE, linewidth=2, solid_capstyle="round", zorder=3)
    ax.scatter(*_centres(result.frames[0].birds), marker="v", s=60, color=BIRD, zorder=5)
    ax.scatter(*_centres(path[:1]), marker="X", s=90, color=DRONE, zorder=6)
    _add_legend(ax, with_particles=False)
    return figure


def animate_flight(result: SimulationResult, step_seconds: float = 0.5) -> FuncAnimation:
    """Animate the flight, one frame per step of the path."""
    path = _require_path(result)
    figure, ax = plt.subplots(figsize=(8, 6), layout="constrained")
    _draw_map(ax, result)
    (trail,) = ax.plot([], [], color=DRONE, linewidth=2, solid_capstyle="round", zorder=3)
    particles = ax.scatter([], [], marker=".", s=22, color=PARTICLE, alpha=0.55, zorder=4)
    birds = ax.scatter([], [], marker="v", s=60, color=BIRD, zorder=5)
    drone = ax.scatter([], [], marker="X", s=90, color=DRONE, zorder=6)
    _add_legend(ax, with_particles=result.config.obstacle_filter.enabled)

    def show(step: int) -> tuple:
        frame = result.frames[step]
        trail.set_data(*_centres(path[: step + 1]))
        birds.set_offsets(list(zip(*_centres(frame.birds), strict=True)))
        drone.set_offsets(list(zip(*_centres([frame.drone]), strict=True)))
        if len(frame.particles):
            particles.set_offsets(frame.particles[:, ::-1] + 0.5)
        particles.set_visible(len(frame.particles) > 0)
        ax.set_title(f"Step {step} of {len(path) - 1}", loc="left")
        return trail, particles, birds, drone

    return FuncAnimation(figure, show, frames=len(path), interval=step_seconds * 1000, repeat=False)


def save_flight(result: SimulationResult, path: Path, step_seconds: float = 0.5) -> None:
    """Save the flight as an animated GIF, or the plan as a still image.

    Raises:
        ValueError: If the run found no path or the file type is not supported.
    """
    suffix = path.suffix.lower()
    if suffix not in {".gif", ".png", ".svg", ".pdf"}:
        raise ValueError(f"Cannot save '{path.name}': use .gif, .png, .svg or .pdf")
    path.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".gif":
        animation = animate_flight(result, step_seconds)
        animation.save(path, writer=PillowWriter(fps=max(1, round(1 / step_seconds))), dpi=80)
    else:
        draw_plan(result).savefig(path, dpi=150)
    plt.close("all")
