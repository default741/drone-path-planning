# Problem formulation

[Reports index](README.md)

The drone must travel across a square grid from a start cell to a goal cell. Houses and trees block it. Birds move at random, and meeting one is undesirable.

## The formal model

| Element | In this project |
|---|---|
| World | An *n* × *n* grid, with *n* drawn from 10 to 29 |
| Cell | A pair (row, column), counted from 0 |
| State for the search | The drone's cell. The birds' positions affect the search but are not part of the state |
| Actions | Eight one-cell moves, plus hovering |
| Cost | 1 per action, diagonal moves included |
| Static obstacles | Houses and trees. The drone may never enter them |
| Dynamic obstacles | Birds. Each one moves −1, 0 or +1 in both directions at every step and stops at the edge |
| Goal test | The drone's cell equals the goal cell |
| Output | A list of cells from start to goal, or "no path" |

The start may be on an obstacle under the original rules, as nothing prevented it.

## The random map

| Item | Grids below 20 | Grids of 20 or more |
|---|---|---|
| Houses attempted | 5–7 | 10–19 |
| Trees | 6–8 | 11–15 |
| Birds | 3–5 | 6–10 |

- Each row and each column becomes a road with probability 0.2. Roads are scenery that keeps trees off them.
- A house is a rectangle of 2 to 4 cells per side, clipped at the edge of the grid.
- The sensing range, which sets how far particles scatter, is drawn from 2 to 8 cells.

All of these numbers are in [`config.py`](../../src/drone_planner/config.py).

## What the planner knows

The proposal described a drone with limited sensing that does not know how many obstacles there are. The code gives the planner more than that. The search looks up houses and trees directly, and the obstacle check reads the true position of every obstacle under its particles. The uncertainty that remains is where the birds will be later.

## Two clocks

The birds move once each time the search expands a cell. Planning therefore takes simulated time, but the drone has not left yet. Under the corrected rules, the flight is then replayed on its own clock: one bird step for each flight step. [Corrections](corrections.md) explains why this matters.

Next: [Architecture](architecture.md)
