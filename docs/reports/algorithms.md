# Algorithms and complexity

[Reports index](README.md)

## The search: A\*

A\* keeps a queue of cells to explore, ordered by *f = g + h*. Here *g* is the number of moves so far and *h* estimates the moves that remain.

```
put the start in the queue
while the queue is not empty:
    take the cell with the lowest f
    if it is the goal: walk back through the parents and return the path
    for each of the 9 possible actions:
        shift the particles by the move
        skip the cell if it holds a house or tree
        skip the cell if the obstacle check says "crowded"
        if this is the cheapest way to the cell so far:
            remember it and put the cell in the queue
    move every bird one random step
return "no path"
```

### Why this is not D\*

The course documents call the search "D\*" or "Dynamic A\*". D\* (Stentz, 1994) keeps its search data and *repairs* the plan when the map changes while the robot is moving. This code runs one search from start to goal, ends before the drone moves and never repairs anything. It is A\* on a map that changes during the search.

### The heuristic

A heuristic is *admissible* if it never overestimates. Only then does A\* guarantee a shortest path on a fixed map.

| Heuristic | Rules | From (0,0) to (4,4) | Admissible here? |
|---|---|---|---|
| Manhattan: row distance + column distance | original | 8 | No. Four diagonal moves are enough |
| Chebyshev: the larger of the two | corrected | 4 | Yes |

With the obstacle check off, all 998 paths found under the corrected rules were as short as breadth-first search allows. Under the original rules, 579 of 613 were. The check itself can also force detours.

## The obstacle check

The check scatters 100 random points (particles) in a square around the current cell and drops those off the grid. For each possible move it shifts all particles by that move, then calculates the share that lies on a house, tree or bird. Above 0.5, the move is rejected. Particles are drawn again once fewer than 50 remain.

### Why this is not a full particle filter

A particle filter (Gordon, Salmond and Smith, 1993) tracks something hidden, such as a bird's position, in a repeated cycle:

| Step in a particle filter | In this project |
|---|---|
| Predict: move particles with a motion model of the target | Particles follow the drone's possible moves, not the birds |
| Update: weight particles by how well they fit a noisy measurement | No weights and no measurements. True positions are read |
| Resample: copy likely particles, drop unlikely ones | None. Particles are redrawn evenly when too few remain |
| Result: an estimate of where the target is | One yes or no for the whole cloud |

### Why it does not help

1. **It answers the wrong question.** The answer is for the whole cloud, not for the cell that the drone wants to enter.
2. **One bird can't trigger it.** Even the smallest sensing area has 25 cells, so one bird covers about 4% of an area that is away from the edge. The threshold is 50%. In practice, houses and trees trigger it, and the search avoids those already. Over seeds 0 to 299, they alone were enough for 88% of the rejections.
3. **The cloud is left behind.** The nine moves add up to zero, so away from the border the particles end each expansion where they began, while the search moves on.
4. **It looks at the wrong time.** It sees the birds during planning, not when the drone will arrive.

![Particles around columns 6 to 12 while the drone is in column 4](../figures/particle_drift.png)

*Step 7 of the flight for seed 84. The particles used to accept this cell are several columns away from the drone.*

[Experiments](experiments.md#does-the-obstacle-check-help) has the measurements.

## Complexity

Let *V* = *n*² be the number of cells, *P* the number of particles (100) and *K* the number of obstacle entries.

| Part | Cost |
|---|---|
| Queue operations | O(log *V*) each |
| Obstacle check, course version | O(*P* · *K*) per move, as each particle searched a list |
| Obstacle check, now | O(*P*) per move |
| Moving the birds, now | O(*V*) per expansion, to rebuild the occupancy grid |
| Whole search with a consistent heuristic, now | O(*V* · (*V* + *P* + log *V*)) |
| Memory | O(*V*) for the search, plus the recorded particle history |

- The number of actions, 9, is a constant and is left out.
- Chebyshev distance is consistent, so a cell's cost is final when it is first expanded. Outdated queue entries can repeat that work, but only a constant number of times per cell.
- Manhattan distance is not consistent here, so cells can be reopened and this bound doesn't apply to the original rules.
- If there is no route, the search explores everything it can reach. This is why failed runs are the slowest.

Next: [Experiments and results](experiments.md)
