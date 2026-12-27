# Corrections to the course version

[Reports index](README.md)

An audit compared the course code with its documents. Fixes that change results are separate switches, so the original behaviour is still available and is still the default.

## Bugs

| # | Bug in the course version | Effect | Fix (switch in `Rules`) |
|---|---|---|---|
| 1 | The move check used `0 < row` instead of `0 <= row`, and the same for columns | Row 0 and column 0 could not be entered | `allow_border_cells` |
| 2 | Start and goal were drawn before the map | They could be on a house or tree | `place_on_free_cells` |
| 3 | A reversed condition ignored the start and goal when both were given | Users could not choose a route | `place_on_free_cells` |
| 4 | Manhattan distance was used with diagonal moves | Paths could be longer than needed | `admissible_heuristic` |
| 5 | House checks compared tuples with lists, and cells with coordinates, so they never matched | Houses covered roads and each other | `separate_houses` |
| 6 | The replay showed bird positions by search step, not flight step | The replay did not show what the drone would meet | `flight_timeline` |
| 7 | `eucledian_distance` returned two numbers instead of one distance | None. It was never used | Removed |

[Experiments](experiments.md#effect-of-each-fix) shows how much each fix matters.

Two smaller points were kept because they are part of the behaviour. The tree and bird loops place one more item than the number drawn. In the original replay, a recorded particle cloud can still be shifted by the next move.

## Changes that do not affect results

- `tqdm` was imported but missing from `requirements.txt`, so the documented installation failed. It is no longer needed.
- `NUM_SIMULATIONS` had no effect, and the README named a function that did not exist. The command line replaces both.
- An unused grid was removed. Supplying both endpoints under the original rules now gives a warning.
- The icons were replaced by drawn shapes, because their sources and licences were not recorded. Houses are now visible where they cover a road; the course version drew the road on top.

## Claims in the course documents

| Course documents | What the code does |
|---|---|
| D\* recalculates the path in real time | One A\* search, finished before take-off |
| A particle filter predicts obstacle movement | A sampling check without weights, measurements or prediction |
| "The optimal path was found 59 times" in 100 runs | Any path was counted, optimal or not. The rate itself is right: 58.4% over 1,000 seeds |
| Exploration and exploitation policy, and other drones (proposal) | Not built |
| Eight possible actions (proposal) | Nine, as hovering is included |

[Algorithms](algorithms.md) explains the first two in detail.

Next: [Limitations and future work](limitations-and-future-work.md)
