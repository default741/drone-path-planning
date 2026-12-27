# Architecture

[Reports index](README.md)

The project is a small Python package. One function, `run_simulation`, builds a scenario from a seed, plans a path and returns everything needed to measure or draw it.

```mermaid
flowchart LR
    CLI[cli] --> SIM[simulation]
    CLI --> EXP[experiments]
    CLI --> VIS[visualization]
    EXP --> SIM
    SIM --> ENV[environment]
    SIM --> AG[agent]
    SIM --> SE[search]
    SE --> AG
    SE --> ENV
    SE --> OF[obstacle_filter]
    OF --> ENV
    VIS -. draws results of .-> SIM
```

| Module | Responsibility |
|---|---|
| [`config`](../../src/drone_planner/config.py) | Every setting, and the switches between original and corrected rules |
| [`environment`](../../src/drone_planner/environment.py) | Creates the map and moves the birds |
| [`agent`](../../src/drone_planner/agent.py) | Start, goal and possible moves |
| [`heuristics`](../../src/drone_planner/heuristics.py) | Manhattan and Chebyshev distance |
| [`obstacle_filter`](../../src/drone_planner/obstacle_filter.py) | The particle-based obstacle check |
| [`search`](../../src/drone_planner/search.py) | A\* and its statistics |
| [`simulation`](../../src/drone_planner/simulation.py) | Joins the parts for one run and builds the replay |
| [`experiments`](../../src/drone_planner/experiments.py) | Runs many seeds in parallel and summarises them |
| [`visualization`](../../src/drone_planner/visualization.py) | Still images and animated flights |
| [`cli`](../../src/drone_planner/cli.py) | The `drone-planner` command |

## Decisions

**One switch per bug fix.** `Rules` has five on/off switches instead of a single "fixed" mode. This keeps the original behaviour testable and lets an experiment measure one fix at a time.

**One random generator, passed in.** The course code used NumPy's global generator without a seed, so no run could be repeated. Each run now owns a `RandomState` created from its seed. This is NumPy's older generator, chosen because it reproduces the number stream of the original code. The order of random draws is therefore part of the behaviour, and the code says so where it matters.

**Sets and a grid instead of lists.** The course code searched lists of every obstacle for every particle. Lookups now use sets and a Boolean grid. The results are identical; [Experiments](experiments.md#speed) gives the timing.

**Drawing is separate.** Planning never imports Matplotlib, so batch runs start faster and need no display.

## Files outside the package

- `experiments/experiments.toml` defines each experiment. `experiments/results` holds one CSV file per experiment and a `summary.json`.
- `tools/record_original_baseline.py` recorded the course version for the [regression test](testing.md).
- `tools/make_figures.py` and `tools/build_whitepaper.py` create the figures and the PDF.

Next: [Algorithms and complexity](algorithms.md)
