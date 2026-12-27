# Drone Path Planning Among Moving Obstacles

A simulated drone finds its way across a random 2-D map of houses, trees and moving birds. It plans with **A\* search** and checks its surroundings with a **particle-based obstacle check**. Everything runs in simulation; nothing here has been tested on a real drone.

Abde Manaaf Ghadiali and Gehna Ahuja built it in fall 2024 for the AI Algorithms course of the Master's in Computer Science at George Washington University. It was later audited, tested and restructured, and this README describes that version.

![A drone flying around houses and trees while birds move](docs/figures/flight.gif)

*A real run (seed 84, corrected rules). Purple dots are the particles the planner used when it accepted each cell.*

## The problem

A drone must get from a start cell to a goal cell without entering a house or a tree, while birds wander at random. Classic grid search assumes that the map stands still. The project asks how far a simple search gets when it doesn't, and whether a cheap sampling check helps the drone avoid the birds.

## Approach

1. **Map.** A square grid of 10 to 29 cells per side with random roads, houses, trees and birds.
2. **Search.** A\* over eight directions plus hovering. After each cell the search expands, every bird takes one random step.
3. **Obstacle check.** Up to 100 particles are scattered around the search position. If more than half of them land on obstacles, the planner rejects the move.
4. **Two sets of rules.** `original` repeats the course submission exactly. `corrected` fixes six bugs found in the audit.

The course documents called the search "D\*" and the check a "particle filter". The code is simpler than both, so this version uses plainer names. [Algorithms](docs/reports/algorithms.md) explains the difference.

## Key results

Each row is 1,000 seeded runs (seeds 0 to 999).

| Rules | Path found | 95% interval | Found paths that were shortest\* |
|---|---|---|---|
| Original | 584 (58.4%) | 55.3–61.4% | 536 of 584 |
| Original, obstacle check off | 613 (61.3%) | 58.2–64.3% | 579 of 613 |
| Corrected | 994 (99.4%) | 98.7–99.7% | 986 of 994 |
| Corrected, obstacle check off | 998 (99.8%) | 99.3–100.0% | 998 of 998 |

\* Compared with breadth-first search around houses and trees, ignoring birds.

![Outcomes of 1,000 runs under each set of rules](docs/figures/outcomes.png)

- **Most original failures came from the test setup, not the search.** In 337 of 416 failed runs the goal was on an obstacle or in a row or column the drone could not enter.
- **The jump to 99.4% is mostly a fairer test.** The corrected rules only set reachable-looking goals and place fewer house cells. It does not mean the planner became that much smarter.
- **The obstacle check does not help.** Over 5,000 further seeds, 13.0% of original-rule paths met a bird with the check on, and 13.0% with it off. It also blocked some solvable maps.

[Experiments and results](docs/reports/experiments.md) has the full tables.

## Installation

You need Python 3.11 or newer. The published results used Python 3.11 and the versions in `requirements.txt`.

```bash
git clone https://github.com/default741/drone-path-planning.git
cd drone-path-planning
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` on macOS and Linux. Then install:

```bash
pip install -c requirements.txt -e ".[dev]"
```

## Usage

```bash
# Plan one path and watch the flight
drone-planner run --seed 84 --rules corrected

# Save it instead (.gif for the flight; .png, .svg or .pdf for the plan)
drone-planner run --seed 84 --rules corrected --no-show --save flight.gif

# Choose the map size, start and goal as ROW,COLUMN
drone-planner run --seed 3 --rules corrected --grid-size 20 --start 0,0 --goal 19,19

# Repeat one published experiment, or leave out --only to repeat them all
drone-planner experiment experiments/experiments.toml --only original corrected
```

`run` uses the original rules unless told otherwise. It exits with 0 if it finds a path, 1 if it doesn't and 2 if the input is invalid. Experiments overwrite the files in `experiments/results`; use `--output` to write elsewhere.

## Testing

```bash
pytest
```

One test replays 1,000 seeds and compares each scenario, path, bird movement and displayed particle cloud with a recording of the course code. The others cover moves, search, the obstacle check, map generation, input errors, experiments and the command line. See [Testing](docs/reports/testing.md).

## Project structure

```
src/drone_planner/    the package: settings, map, drone, search, obstacle check, drawing, CLI
tests/                tests, and the recorded results of the course version
experiments/          experiment definitions (TOML) and saved results
tools/                scripts that make the figures, the PDF and the recording
docs/                 whitepaper, learning guide, reports, figures and course documents
```

## Limitations

- The drone never replans in flight. The whole path is fixed before it leaves.
- The obstacle check reads true positions from the simulator. There is no sensor noise.
- The world is a flat grid with no wind, battery, size or speed, and the drone may slip diagonally between two obstacles that touch at a corner.

[Limitations and future work](docs/reports/limitations-and-future-work.md) lists the rest.

## Documents

- [Whitepaper](docs/whitepaper.md) ([PDF](docs/whitepaper.pdf))
- [Learning guide](docs/learning-guide.md): every term explained, from basic to advanced
- [Reports](docs/reports/README.md): problem, architecture, algorithms, experiments, testing, corrections, limitations
- [Course proposal](docs/original/proposal_redacted.pdf) and [work statements](docs/original/work_statements_redacted.pdf), with student IDs removed

## Credits

According to the work statements that the team submitted:

- **Abde Manaaf Ghadiali:** particle-filter code, drone agent, state-space design, search optimisation and refactoring.
- **Gehna Ahuja:** environment and its display, the base search, and fixes to the particle filter.

The authors state that they wrote the course code from scratch and used ChatGPT to understand particle filters. The later audit, restructuring, tests, experiments and documents were prepared with the AI assistant Claude Code.

The project uses [NumPy](https://numpy.org) and [Matplotlib](https://matplotlib.org). Background reading is listed in the [whitepaper](docs/whitepaper.md#references).

## Licence

No licence has been chosen yet, so all rights stay with the authors.
