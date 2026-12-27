# Learning guide

This guide explains the terms used in this project, from basic to advanced. Each entry has a short definition, a plain explanation and its role in the project. If you are new to the subject, read it in order.

**Contents**

1. [The world and the drone](#1-the-world-and-the-drone)
2. [Finding a path](#2-finding-a-path)
3. [Worlds that change](#3-worlds-that-change)
4. [Uncertainty and particles](#4-uncertainty-and-particles)
5. [Measuring results](#5-measuring-results)
6. [Software terms](#6-software-terms)

---

## 1. The world and the drone

### Drone (UAV)
**Definition:** an aircraft without a pilot on board; UAV stands for *unmanned aerial vehicle*.
**In plain words:** a flying robot, steered by a person or by software.
**In this project:** the drone is a point that moves from cell to cell on a flat map. It has no size, speed or battery.

### Simulation
**Definition:** a program that imitates a real process.
**In plain words:** a practice world where mistakes cost nothing.
**In this project:** everything is simulated. No real drone has flown these paths.

### Grid and cell
**Definition:** a grid divides space into equal squares, called cells.
**In plain words:** a chessboard laid over a map.
**In this project:** the map has 10 to 29 cells per side. A cell is written (row, column), counted from 0:

```
row 2 | .  .  .
row 1 | .  D  .      D is at (1, 1)
row 0 | .  .  .
        0  1  2  column
```

### Agent and environment
**Definition:** an agent observes and acts; the environment is everything around it.
**In plain words:** the player and the game board.
**In this project:** the drone is the agent. Roads, houses, trees and birds form the environment.

### Static and dynamic obstacles
**Definition:** static obstacles stay in place; dynamic obstacles move.
**In plain words:** a wall and a passer-by.
**In this project:** houses and trees are static and always block the drone. Birds are dynamic.

### State
**Definition:** the information that describes the situation at one moment.
**In plain words:** what you would write down to continue a paused game.
**In this project:** the search uses only the drone's cell as its state. The birds' positions are left out, which is one reason why the plan can't avoid them well.

### Action
**Definition:** a choice that changes the state. All available choices form the *action space*.
**In plain words:** the legal moves.
**In this project:** eight moves to neighbouring cells, plus hovering:

```
↖ ↑ ↗
← • →      • = hover
↙ ↓ ↘
```

### Sensor and sensing range
**Definition:** a sensor measures the surroundings; its range is how far it reaches.
**In plain words:** eyes, and how far they can see.
**In this project:** there is no simulated sensor. "Sensing range" (2 to 8 cells) only sets how far the particles are scattered.

---

## 2. Finding a path

### Path planning
**Definition:** finding a route from start to goal that avoids obstacles.
**In plain words:** what a navigation app does, but around objects instead of along roads.
**In this project:** the result is a list of cells, such as `(1, 9), (2, 10), (3, 10), (4, 10), (5, 10)`.

### Cost and shortest path
**Definition:** the cost is the total price of a path; a shortest path has the lowest cost.
**In plain words:** the bill for the trip.
**In this project:** every move costs 1, diagonal moves too. The path above has 5 cells and costs 4.

### Graph, node and edge
**Definition:** a graph is a set of nodes joined by edges.
**In plain words:** towns and the roads between them.
**In this project:** each free cell is a node, and each possible move is an edge.

### Breadth-first search (BFS)
**Definition:** a search that visits all cells one move away, then two moves away, and so on.
**In plain words:** ripples from a stone dropped in water. The first ripple to touch the goal used the fewest moves.
**In this project:** it is the referee. It gives the shortest possible length, against which the planner is judged.

### Frontier and priority queue
**Definition:** the frontier holds cells that were found but not explored yet; a priority queue always hands out the most promising one first.
**In plain words:** a to-do list that sorts itself by urgency.
**In this project:** the queue is sorted by the estimated total length of a path through each cell.

### Expanding a cell
**Definition:** taking a cell from the frontier and looking at its neighbours.
**In plain words:** arriving at a crossroads and noting every exit.
**In this project:** corrected runs expand 25 cells on average. The birds move after each expansion.

### Heuristic
**Definition:** a quick estimate of the cost that remains.
**In plain words:** "as the crow flies".
**In this project:** a formula on the row and column distances, described in the next two entries.

### Manhattan distance
**Definition:** row distance plus column distance.
**In plain words:** walking around city blocks, without shortcuts through buildings.
**In this project:** used by the original rules. From (0,0) to (4,4) it gives 8, although 4 diagonal moves are enough.

### Chebyshev distance
**Definition:** the larger of the row and column distances.
**In plain words:** the number of moves a chess king needs on an empty board.
**In this project:** used by the corrected rules. From (0,0) to (4,4) it gives 4, which is exact.

### Admissible heuristic
**Definition:** a heuristic that never overestimates.
**In plain words:** an optimist. It may promise too short a trip, but never scares you away from the best route.
**In this project:** with diagonal moves, Chebyshev distance is admissible and Manhattan distance is not.

### A\* search
**Definition:** a search that expands the cell with the lowest *f = g + h*: cost so far plus estimated cost to go.
**In plain words:** at each crossroads, add the distance walked to the distance left, and try the most promising road first.
**In this project:** this is the planner. For a goal at (4,4), a cell at (2,2) reached in 2 moves has g = 2, h = 2 and f = 4.

### Optimal and complete
**Definition:** an *optimal* method returns the best path; a *complete* one finds a path whenever there is one.
**In plain words:** "never wastes a step" and "never gives up too early".
**In this project:** without the obstacle check, the search found a path for every reachable goal in 1,000 runs. With the corrected heuristic, those paths were also the shortest.

### Time complexity
**Definition:** how the work grows as the problem grows, written as O(...).
**In plain words:** if the map doubles, does the wait double, or grow fourfold?
**In this project:** see [Algorithms and complexity](reports/algorithms.md#complexity).

---

## 3. Worlds that change

### Random walk
**Definition:** a movement in which every step is random.
**In plain words:** someone who tosses a coin at every corner.
**In this project:** each bird changes its row by −1, 0 or +1, and its column in the same way.

### Replanning
**Definition:** updating the plan after something has changed.
**In plain words:** "Recalculating route."
**In this project:** not done. The path is fixed before the drone leaves. It is the first item of [future work](reports/limitations-and-future-work.md#future-work).

### D\* and D\* Lite
**Definition:** search methods that repair an existing path when the map changes, instead of starting again.
**In plain words:** after a road closure, changing only the affected part of the route.
**In this project:** the course documents used the name D\*, but the code is A\*. [Algorithms](reports/algorithms.md#why-this-is-not-d) explains why.

### Search in space and time
**Definition:** a search whose state includes the time, so that a cell can be free now and blocked later.
**In plain words:** crossing a street when there is a gap in the traffic, not only where the street is narrow.
**In this project:** not used, but suggested as future work.

### SLAM and probabilistic roadmaps
**Definition:** SLAM (*simultaneous localisation and mapping*) builds a map while finding one's own position on it. A probabilistic roadmap (PRM) joins random free points into a network of routes.
**In plain words:** drawing a map of a dark house as you feel your way through it; and planning with a net of random stepping stones.
**In this project:** the proposal lists both as existing approaches. Neither is used.

---

## 4. Uncertainty and particles

### Probability
**Definition:** a number from 0 (never) to 1 (always) for how likely something is.
**In plain words:** a 0.2 chance of rain means rain on about 2 such days in 10.
**In this project:** each row or column is a road with probability 0.2.

### Sampling
**Definition:** examining a random selection instead of everything.
**In plain words:** tasting one spoon of soup.
**In this project:** 100 random points stand in for the whole area around the drone.

### Particle
**Definition:** one random guess about an unknown value.
**In plain words:** one pin on a map that says "maybe here".
**In this project:** a particle is a cell near the search position. Particles are the purple dots in the animations.

### Particle filter
**Definition:** a method that tracks something hidden with many weighted guesses, repeating three steps: predict, weight, resample.
**In plain words:** to find a lost cat, imagine 100 places where it could be. Move each guess as a cat would move. After a distant "meow", trust the guesses that fit the sound and drop the others.
**In this project:** the course version was meant to be one, but the weighting, measuring and resampling steps are missing.

### The obstacle check
**Definition:** this project's own test: reject a move if more than half of the particles lie on obstacles.
**In plain words:** throwing 100 pebbles in the dark and turning back if most of them hit something.
**In this project:** it notices blocks of houses, not single birds:

```
. . . . .        25 cells and one bird (B):
. . . . .        about 4% of the particles hit it,
. . B . .        and a rejection needs more than 50%.
. . . . .
. . . . .
```

### Threshold
**Definition:** the limit at which an answer changes from "no" to "yes".
**In plain words:** the temperature at which a thermostat switches on.
**In this project:** 0.5, or half of the particles.

---

## 5. Measuring results

### Random seed
**Definition:** a number that fixes the sequence of a random generator.
**In plain words:** a code for a shuffled deck. The same code always gives the same order.
**In this project:** seed 84 with the corrected rules always gives the flight shown in the README.

### Baseline
**Definition:** the reference result that others are compared with.
**In plain words:** the "before" photo.
**In this project:** the course code run on seeds 0 to 999, with 584 paths found.

### Ablation
**Definition:** removing or changing one part to see what it contributes.
**In plain words:** leaving out one ingredient to learn whether it matters.
**In this project:** switching off the obstacle check showed that it does not help.

### Confidence interval
**Definition:** a range of values that fit the data; "95%" describes how often such ranges contain the true value.
**In plain words:** "about 58%, give or take 3".
**In this project:** 584 of 1,000 gives 55.3% to 61.4%.

### Precision and recall
**Definition:** precision is the share of alarms that are right; recall is the share of real events that raise an alarm.
**In plain words:** for a smoke detector: how many alarms were real fires, and how many fires set it off?
**In this project:** for birds, the obstacle check has 1.7% precision and 3.8% recall under the original rules.

### Base rate
**Definition:** how common something is before you look at any evidence.
**In plain words:** if it rains on 9 days in 10, always forecasting rain looks clever.
**In this project:** a bird is on 1.3% of checked cells, so 1.7% precision is little better than guessing.

---

## 6. Software terms

### Package and module
**Definition:** a module is one Python file; a package is a folder of modules.
**In plain words:** chapters and the book.
**In this project:** the package is `drone_planner`. [Architecture](reports/architecture.md) shows its modules.

### Command line interface (CLI)
**Definition:** a way to use a program by typing commands.
**In plain words:** giving orders by text instead of by button.
**In this project:** `drone-planner run --seed 84 --rules corrected`.

### Virtual environment
**Definition:** a separate set of installed Python packages for one project.
**In plain words:** its own toolbox, so that projects don't borrow each other's tools.
**In this project:** the `.venv` folder from the installation steps.

### Configuration
**Definition:** settings kept apart from the logic.
**In plain words:** the dials on the machine, not the gears inside.
**In this project:** `config.py` for the settings and `experiments.toml` for the experiments.

### Refactoring
**Definition:** changing the structure of code without changing what it does.
**In plain words:** tidying the kitchen while the menu stays the same.
**In this project:** the course scripts became a package, and the original rules still give the same results.

### Unit test and regression test
**Definition:** a unit test checks one small part; a regression test checks that something that worked still works.
**In plain words:** testing one light bulb, and checking after building work that the lights still come on.
**In this project:** the regression test compares 1,000 runs with the course version. See [Testing](reports/testing.md).

### Reproducibility
**Definition:** others can get the same results from the same materials.
**In plain words:** a recipe that works in every kitchen.
**In this project:** fixed seeds, exact package versions and saved experiment definitions make it possible.

---

Back to the [project README](../README.md)
