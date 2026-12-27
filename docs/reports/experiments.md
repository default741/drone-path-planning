# Experiments and results

[Reports index](README.md)

All numbers come from seeded simulations that you can repeat:

```bash
drone-planner experiment experiments/experiments.toml
```

The [definitions](../../experiments/experiments.toml) and [saved results](../../experiments/results/summary.json) are in the repository. The course report gave 59 successes in 100 unseeded runs; the larger baseline here gives 58.4%, which agrees.

## What is measured

- **Path found:** the search reached the goal. Intervals are 95% Wilson score intervals.
- **Reachable:** breadth-first search finds a route around houses and trees, under the same movement rules.
- **Shortest:** the path has as few moves as that breadth-first route.
- **Meets a bird:** at one or more steps of the replay, the drone and a bird share a cell.

## Main results

Seeds 0 to 999:

| Rules | Obstacle check | Found | 95% interval | Reachable | Shortest | Mean cells expanded |
|---|---|---|---|---|---|---|
| Original | on | 584 | 55.3–61.4% | 613 | 536 | 97.0 |
| Original | off | 613 | 58.2–64.3% | 613 | 579 | 101.0 |
| Corrected | on | 994 | 98.7–99.7% | 998 | 986 | 25.0 |
| Corrected | off | 998 | 99.3–100.0% | 998 | 998 | 25.0 |

With the check off, the search found a path every time one existed. The original search was therefore sound; what it was asked to do was often impossible.

## Why runs fail

![Outcomes of 1,000 runs under each set of rules](../figures/outcomes.png)

| Outcome | Original | Corrected |
|---|---|---|
| Path found | 584 | 994 |
| Goal on a house or tree | 230 | 0 |
| Goal in row or column 0 | 107 | 0 |
| Walled off by houses, trees or the border rule | 50 | 2 |
| Blocked by the obstacle check | 29 | 4 |

If a goal was both on an obstacle and in row or column 0, it is counted under the second.

## Effect of each fix

Each row changes one rule and leaves the others as in the original.

| Fix | Found | Change | Shortest among found |
|---|---|---|---|
| None (original) | 584 | | 536 (91.8%) |
| Heuristic | 581 | −3 | 561 (96.6%) |
| Border cells | 682 | +98 | 622 (91.2%) |
| House placement | 734 | +150 | 674 (91.8%) |
| Start and goal placement | 817 | +233 | 749 (91.7%) |
| All | 994 | +410 | 986 (99.2%) |

- Placement matters most, as it removes goals that nothing could reach.
- The heuristic fix improves path quality, not the success rate. The change of −3 is within random variation.
- **The success rates of the original and corrected rules are not a like-for-like comparison.** The corrected rules create easier, better-formed maps. The gain says more about the test than about the planner.

## Does the obstacle check help?

No. This was tested on 5,000 new seeds (1000 to 5999) for each setting.

![Share of paths that meet a bird with the check on and off](../figures/bird_meetings.png)

| Rules | Check | Found | Paths that meet a bird |
|---|---|---|---|
| Original | on | 3,079 | 399 (13.0%) |
| Original | off | 3,180 | 414 (13.0%) |
| Corrected | on | 4,967 | 725 (14.6%) |
| Corrected | off | 4,989 | 652 (13.1%) |

Under neither set of rules did the check reduce meetings. The slightly higher rate under the corrected rules is close to the edge of what chance explains, so it should not be read as harm. What the check does reliably is reject solvable maps: 101 under the original rules and 22 under the corrected ones.

In the smaller 1,000-seed runs, the original rules gave 67 meetings in 584 paths with the check on and 98 in 613 with it off. That looked like a benefit, and the larger runs showed it was chance.

The check's own accuracy explains the result. In the original runs (seeds 0 to 999):

| Question | Answer |
|---|---|
| When it rejects a cell, how often is a bird there? (precision) | 1.7% (375 of 21,918) |
| How often is a bird on any checked cell? | 1.3% (9,890 of 735,166) |
| How many of the birds on checked cells does it catch? (recall) | 3.8% (375 of 9,890) |

A rejection is hardly better than a guess. [Algorithms](algorithms.md#why-it-does-not-help) gives four reasons.

The two sets of rules replay flights differently, so compare the check on and off within one set, not between the sets.

## Speed

The restructured code gives identical results faster. For seeds 0 to 99, one after another on one Windows PC, planning took 28.9 s in total with the course code and 1.9 s now, about 15 times faster. Most of the gain comes from replacing list searches with a grid lookup. This was measured once, so treat it as approximate.

Next: [Testing](testing.md)
