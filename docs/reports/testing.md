# Testing

[Reports index](README.md)

Run all tests with `pytest`. They need no display.

| File | What it checks |
|---|---|
| [`test_original_behaviour.py`](../../tests/test_original_behaviour.py) | The original rules repeat the course code for 1,000 seeds |
| [`test_planner.py`](../../tests/test_planner.py) | Moves, heuristics, search, obstacle check, map generation, complete runs and input errors |
| [`test_experiments_and_cli.py`](../../tests/test_experiments_and_cli.py) | Experiment files, summaries, parallel runs, image export and exit codes |

## The regression test

Restructuring working code is risky, because a small change in the order of random draws changes every result. The unmodified course code was therefore run for seeds 0 to 999, and these facts were recorded for each one:

- grid size, sensing range, start and goal
- the complete path, or that there was none
- a fingerprint of every bird position over time
- a fingerprint of the particles shown in the replay

The test repeats all 1,000 runs with the new code and requires every value to match. To make the recording again, check out the last commit before the restructuring (`fc0ca01`) in a separate folder and run [`tools/record_original_baseline.py`](../../tools/record_original_baseline.py) on it.

## Properties worth testing

- With the obstacle check off, corrected paths are exactly as long as breadth-first search says they must be.
- Every path starts and ends in the right cells, moves one cell at a time and avoids houses and trees.
- Birds move at most one cell per step and stay on the grid.
- The same seed gives the same result, and the number of parallel processes changes nothing.
- A grid too small for its obstacles gives an error. The course code would have looped forever.

## Not covered

- The live animation window. Tests save images but do not open a window.
- The look of the images, which was checked by eye.
- Other platforms. The project was tested on Windows with Python 3.11 only.

Formatting (Black), linting (Ruff) and type checks (mypy) are set up in `pyproject.toml`:

```bash
black --check .
ruff check .
mypy
```

Next: [Corrections to the course version](corrections.md)
