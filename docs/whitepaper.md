# Path Planning Among Moving Obstacles

**A\* search with a particle-based obstacle check on a simulated grid**

Abde Manaaf Ghadiali · December 2026

*This paper began as a graduate course project by Abde Manaaf Ghadiali and Gehna Ahuja for the AI Algorithms course at George Washington University (fall 2024). It describes the later, audited version. All results come from simulation.*

## Abstract

We study a drone that must cross a random two-dimensional map of houses, trees and moving birds. The planner combines A\* search with an obstacle check that rejects moves in crowded surroundings. An audit of the course version reproduced its success rate, 58.4% over 1,000 seeded maps, and traced most failures to the test setup instead of the search: in 337 of 416 failed runs, the goal was on an obstacle or in a row or column that the drone could not enter. After six corrections, the planner finds a path on 99.4% of maps, mainly because the maps are now well formed. The obstacle check does not work as intended. Over 5,000 further maps, 13.0% of paths met a bird with the check on and 13.0% with it off. We explain why, and what a better design needs.

## 1. Introduction

Drones share their space with things that move. Grid search methods such as A\* [1] find shortest paths on a fixed map, but a plan can be out of date before it is carried out. There are two well-known responses. Replanning methods such as D\* [2] and D\* Lite [3, 4] repair the plan as the map changes. Particle filters [5] estimate where hidden or moving objects are.

The course project set out to combine the two. Its documents describe D\* with a particle filter. The audit found something simpler: one A\* search during which the birds move, and an obstacle check without the steps that define a particle filter. This paper describes what the code does, measures it and draws lessons from the gap.

It contributes:

- a reproducible simulation, with the original behaviour kept and tested over 1,000 seeds;
- an analysis of why runs fail, and of the effect of each correction;
- a negative result on the obstacle check, with an explanation.

## 2. Problem formulation

The world is an *n* × *n* grid, with *n* between 10 and 29. A state is the drone's cell (row, column). There are nine actions: a move to one of the eight neighbouring cells, or hovering. Each action costs 1.

Houses and trees are static obstacles that the drone may not enter. Birds are dynamic obstacles. At each step, a bird changes its row and its column by −1, 0 or +1 at random, and stops at the edge. Given a start and a goal, the planner returns a list of cells or reports that there is no path. Meeting a bird means sharing a cell with it at the same step.

Maps are random. Rows and columns become roads with probability 0.2; roads are scenery that keeps trees away. Grids below 20 cells per side have 5–7 attempted houses, 6–8 trees and 3–5 birds. Larger grids have 10–19, 11–15 and 6–10. The planner can read all obstacle positions, so the only uncertainty is where the birds will be later.

![Example map with a planned path](figures/plan.png)

*Figure 1. A planned path of 18 moves on a 20 × 20 map (seed 84, corrected rules), with the birds at departure.*

## 3. Method

### 3.1 Search

The planner is A\*. It expands cells in order of *f = g + h*, where *g* is the number of moves so far and *h* estimates the moves that remain. After each expansion, all birds take one step. The path is complete before the drone departs, and it is not changed in flight.

The original version estimates *h* with Manhattan distance. A diagonal move reduces that by 2 but costs only 1, so it can overestimate, and A\* loses its guarantee of a shortest path. The corrected version uses Chebyshev distance, the larger of the row and column distances, which never overestimates here.

### 3.2 Obstacle check

The check scatters 100 particles evenly in a square around the current cell, 2 to 8 cells in each direction, and drops those off the grid. For each possible move, all particles shift by that move. If more than half of them then lie on a house, tree or bird, the move is rejected. Particles are drawn again when fewer than 50 remain.

A particle filter would move the particles with a model of the *birds*, weight them by a noisy measurement and resample them. The check does none of these. It gives one answer for the whole cloud.

### 3.3 Corrections

The corrected rules change six things. The drone may enter row 0 and column 0. Start and goal are drawn from different free cells. A start and goal chosen by the user are respected. The heuristic is admissible. Houses no longer cover roads or each other. In the replay, birds move once per flight step. Five switches control these changes, so that each can be tested alone.

## 4. Experimental setup

Each run is fixed by its seed. The main experiments use seeds 0 to 999, and the comparison of bird meetings uses 5,000 new seeds, 1000 to 5999. Breadth-first search around houses and trees shows whether a goal can be reached, and the fewest moves needed. Intervals are 95% Wilson score intervals.

The code is written in Python 3.11 with NumPy [6] and Matplotlib [7]. A regression test confirms that the original rules match the unmodified course code in scenario, path, bird movement and displayed particles for all 1,000 seeds.

## 5. Results

### 5.1 Success and path quality

| Rules | Check | Path found | 95% interval | Reachable goals | Shortest paths |
|---|---|---|---|---|---|
| Original | on | 584 of 1,000 | 55.3–61.4% | 613 | 536 of 584 |
| Original | off | 613 of 1,000 | 58.2–64.3% | 613 | 579 of 613 |
| Corrected | on | 994 of 1,000 | 98.7–99.7% | 998 | 986 of 994 |
| Corrected | off | 998 of 1,000 | 99.3–100.0% | 998 | 998 of 998 |

*Table 1. Main results for seeds 0 to 999.*

Without the check, the search finds a path whenever one exists. With the corrected heuristic, every one of those paths is also the shortest.

### 5.2 Why runs fail

![Outcomes of 1,000 runs under each set of rules](figures/outcomes.png)

*Figure 2. Outcomes for seeds 0 to 999. Each middle row applies one correction to the original rules.*

Of the 416 failures under the original rules, 230 had a goal on an obstacle, 107 a goal in row or column 0, and 50 a goal that was walled off. The check blocked the other 29. Placing the start and goal on free cells helps most (817 found), followed by the house correction (734) and the border correction (682). The heuristic correction leaves the success rate as it was (581), but raises the share of shortest paths from 91.8% to 96.6%.

### 5.3 Does the check avoid birds?

![Share of paths that meet a bird with the check on and off](figures/bird_meetings.png)

*Figure 3. Paths that meet a bird, for seeds 1000 to 5999, with 95% intervals.*

Under the original rules, 399 of 3,079 paths met a bird with the check on, and 414 of 3,180 with it off; both are 13.0%. Under the corrected rules the figures were 725 of 4,967 (14.6%) and 652 of 4,989 (13.1%). In neither case did the check reduce meetings. It also rejected 101 and 22 solvable maps.

In the original 1,000 runs, a bird was on the checked cell in 1.7% of rejections, against 1.3% of all checks. The check caught 3.8% of the birds on checked cells.

## 6. Discussion

**Check the test before the algorithm.** A success rate of 58% looked like a weak planner. Most of the failures were impossible tasks. The rise to 99.4% should be read in the same way: it mostly measures better maps, not a better planner.

**The check fails by design, not by tuning.** We see four reasons. It judges an area, although the drone needs to know about one cell. A single bird covers about 4% of even the smallest full sensing area, far below the 50% threshold, so mostly houses and trees trigger it. The nine candidate moves cancel out, so the cloud stays behind as the search advances (Figure 4). And it sees where birds are during planning, not where they will be when the drone arrives.

![Particle cloud far from the drone](figures/particle_drift.png)

*Figure 4. Step 7 of the flight in Figure 1. The particles (purple) that were used to accept this cell are several columns away from the drone.*

**Small samples mislead.** Over the first 1,000 seeds, the check seemed to reduce meetings with birds (67 of 584 paths against 98 of 613). Over 5,000 new seeds the difference disappeared.

## 7. Limitations

The world is a flat grid without speed, wind, battery or drone size. Diagonal moves cost as much as straight ones and may pass between obstacles that touch at a corner. Obstacle positions are read without noise. Birds move at random and ignore the drone. All maps come from one generator, and the planner was not compared with D\* Lite or other planners. Swapping cells with a bird is not counted as a meeting. No real drone was involved.

## 8. Future work

The most useful step is to replan in flight, with repeated A\* as a baseline and D\* Lite [3] as the efficient version. The check should be replaced by an estimate, for each cell, of the chance that a bird is there on arrival. A real particle filter with noisy, range-limited measurements would make the sensing problem realistic. Searching in space and time, as in cooperative pathfinding [8], would allow the drone to wait for a bird to pass.

## 9. Conclusion

The project shows how far simple grid search goes in a changing world: it finds a path almost whenever there is one, but it does not avoid what moves. The obstacle check that was meant to close this gap has no measurable benefit. Seeds, a reference search and the comparison with the check switched off made both facts visible, and they give the next version a baseline to beat.

## Credits

Course project by Abde Manaaf Ghadiali (particle-filter code, drone agent, state-space design, search optimisation, refactoring) and Gehna Ahuja (environment and display, base search, fixes to the particle filter), according to their work statements. The later audit, restructuring, tests, experiments and this paper were prepared with the AI assistant Claude Code.

## References

1. P. Hart, N. Nilsson and B. Raphael, "A Formal Basis for the Heuristic Determination of Minimum Cost Paths," *IEEE Transactions on Systems Science and Cybernetics*, vol. 4, no. 2, pp. 100–107, 1968. [doi:10.1109/TSSC.1968.300136](https://doi.org/10.1109/TSSC.1968.300136)
2. A. Stentz, "Optimal and efficient path planning for partially-known environments," *Proc. IEEE International Conference on Robotics and Automation*, pp. 3310–3317, 1994. [doi:10.1109/ROBOT.1994.351061](https://doi.org/10.1109/ROBOT.1994.351061)
3. S. Koenig and M. Likhachev, "D\* Lite," *Proc. AAAI Conference on Artificial Intelligence*, 2002. [aaai.org](https://aaai.org/papers/00476-AAAI02-072-d-lite/)
4. S. Koenig and M. Likhachev, "Fast replanning for navigation in unknown terrain," *IEEE Transactions on Robotics*, vol. 21, no. 3, pp. 354–363, 2005. [doi:10.1109/TRO.2004.838026](https://doi.org/10.1109/TRO.2004.838026)
5. N. J. Gordon, D. J. Salmond and A. F. M. Smith, "Novel approach to nonlinear/non-Gaussian Bayesian state estimation," *IEE Proceedings F*, vol. 140, no. 2, 1993. [doi:10.1049/ip-f-2.1993.0015](https://doi.org/10.1049/ip-f-2.1993.0015)
6. C. R. Harris et al., "Array programming with NumPy," *Nature*, vol. 585, pp. 357–362, 2020. [doi:10.1038/s41586-020-2649-2](https://doi.org/10.1038/s41586-020-2649-2)
7. J. D. Hunter, "Matplotlib: A 2D Graphics Environment," *Computing in Science & Engineering*, vol. 9, no. 3, pp. 90–95, 2007. [doi:10.1109/MCSE.2007.55](https://doi.org/10.1109/MCSE.2007.55)
8. D. Silver, "Cooperative Pathfinding," *Proc. AAAI Conference on Artificial Intelligence and Interactive Digital Entertainment*, vol. 1, no. 1, pp. 117–122, 2005. [doi:10.1609/aiide.v1i1.18726](https://doi.org/10.1609/aiide.v1i1.18726)

The course project also used these introductions: H. Choset's [A\* and D\* slides](https://www.cs.cmu.edu/~motionplanning/lecture/AppH-astar-dstar_howie.pdf), M. Mantelli's articles on particle filters ([part 1](https://medium.com/@mathiasmantelli/particle-filter-part-1-introduction-fb6954bc12ec), [part 2](https://medium.com/@mathiasmantelli/particle-filter-part-2-intuitive-example-and-equations-0716223b862b)), and H. Liu et al., ["An Autonomous Path Planning Method for Unmanned Aerial Vehicle based on A Tangent Intersection and Target Guidance Strategy"](https://arxiv.org/abs/2006.04103), 2020.
