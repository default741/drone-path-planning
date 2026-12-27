# Limitations and future work

[Reports index](README.md)

## Limitations

**Planning**
- The drone does not replan in flight. A bird that crosses the path later is not avoided.
- The search does not model time. It cannot plan to arrive at a cell after a bird has left, and hovering is never useful to it.
- The obstacle check does not reduce meetings with birds and sometimes blocks a valid route.

**Model**
- The world is a 2-D grid. There is no altitude, speed, turning, battery, wind or drone size.
- A diagonal move costs the same as a straight one, though it is about 1.4 times as long.
- The drone may pass diagonally between two obstacles that touch at a corner.
- Obstacle positions come straight from the simulator, without noise or hidden areas.
- Birds move at random and do not react to the drone. Real birds behave differently.

**Evaluation**
- All maps come from one random generator. Results may not carry over to other maps.
- The planner was compared with breadth-first search and with itself without the check, not with D\* Lite or other planners.
- Meeting a bird means sharing a cell at the same step. Swapping cells with a bird is not counted.

## Future work

In the order that seems most useful:

1. **Replan in flight.** Move the drone one step, look again and update the plan. D\* Lite (Koenig and Likhachev, 2002) was designed for this, and running A\* again at each step is the natural baseline.
2. **Check cells, not areas.** Estimate for each cell how likely a bird is to be there on arrival. For random walkers this can be calculated directly.
3. **Build a real particle filter.** Give each bird its own set of weighted particles, add noisy range-limited measurements and resample. It would replace the current check and could then be compared with point 2.
4. **Search in space and time.** Let the state be (row, column, step), as in cooperative pathfinding (Silver, 2005). Waiting then becomes a useful action.
5. **Improve the model.** Charge about 1.4 for diagonal moves, forbid cutting corners, and add altitude.

Full references are in the [whitepaper](../whitepaper.md#references).

Back to the [reports index](README.md)
