# Final Report - Smart Courier Planner

Design (Phase 1) is in `DESIGN.md`. All figures below come from `benchmark.py` / `main.py` (seeded, reproducible;
absolute times are from the machine used to build the project and will differ on yours).

## Phase 2 - Prioritisation and box filling
**Sorting.** Parcels are ordered by `(deadline, -priority, id)` with merge sort (`outputs/trace_small.txt`, rank table).
Example on the small dataset: P0010 (due 4.7 h) ranks first, then P0015 (12.7 h), P0006 (14.4 h) ...

**DP evidence.** `--dp-demo` prints the DP value table for a toy case (items A(5,10) B(4,40) C(6,30) D(3,50), capacity 10).
The last cell is 90 and back-tracking returns **B + D** (weights 4+3 = 7 <= 10). Unit tests compare the DP with exhaustive
search on 60 random instances (all equal), and check chosen weight <= capacity.

**Packing plan (small dataset, van 40 kg).** Trip 1 loads 10 of 15 parcels: 38.6 kg of 40 kg, total value 291, including both
critical (priority 3) parcels. The remaining 5 go on trips 2-3. Total: 3 trips, 15/15 parcels planned.

## Phase 3 - Route maker
Customer graph: adjacency list, 12 nodes / 25 roads (small), 60 / 133 (medium), 300 / 631 (large).
Dijkstra gives the distance from the depot and from every stop to every other stop plus the actual road path.
Example (small, trip 1): `Depot -> C10 -> C3 -> C7 -> C4 -> C5 -> C8 -> C11 -> Depot`, **71.13 km**; legs are listed with
their road paths, e.g. `C3 -> C7 9.97 km via C3-Depot-C7` (the shortest road between those customers passes the depot).
Route map: `outputs/route_map_small.png`. Dijkstra was verified against Floyd-Warshall on a 25-node graph.

**Approximation quality** (40 random 8-stop trips vs brute-force optimum):

| Method | mean length / optimal | worst case |
|---|---|---|
| Nearest neighbour | 1.067 | 1.174 |
| NN + 2-opt | 1.006 | 1.074 |

On 320 stops (400-node graph) 2-opt shortened NN from 426.3 km to 367.3 km (-13.8 %) at ~10x the heuristic time.

## Phase 4 - Performance testing
Datasets: small (15 parcels), medium (200), large (2000 parcels, 300 nodes).

| Dataset | Trips | Total km | Baseline | + Dijkstra cache | + sort once |
|---|---|---|---|---|---|
| small | 3 | 153.15 | 0.6 ms | 0.5 ms | 0.4 ms |
| medium | 21 | 1741.55 | 26.3 ms | 24.5 ms | 20.7 ms |
| large | 158 | 17493.54 | 825 ms | 663 ms | 365 ms |

Identical total kilometres in all three configurations = the optimisations do not change results (also unit-tested).

Per-step time on *large* after optimisation: sorting 4.7 ms, **knapsack DP 270 ms (dominant)**, Dijkstra 53 ms, TSP 5 ms.

Component comparisons (charts in `outputs/`):
* **Sorting, 4000 parcels:** merge 8.3 ms, quick 7.2 ms, insertion 360 ms, built-in Timsort 1.1 ms (C implementation).
  Insertion sort's O(n^2) growth is clear; merge sort is stable and has no bad case, so it is the selected algorithm.
* **Knapsack, 400 parcels, 1000 weight units:** DP 15.9 ms vs greedy 0.07 ms; greedy reached 99.6-100 % of the optimal value.
* **Routing, 320 stops:** Dijkstra from every stop 62 ms, NN 6.5 ms, NN+2-opt 62 ms.
* Dijkstra runs: 2117 -> 300 on large with memoisation (each source computed once).

**Optimisation comments / future work**
1. Sort once: removing parcels from a sorted list keeps it sorted; re-sorting every trip cost 290 ms of 825 ms. Done.
2. Memoise Dijkstra per source: done (7x fewer runs). Further: precompute all-pairs once or use contraction hierarchies / A*.
3. DP dominates; options: shrink the pool, use bitsets / NumPy rows, or the greedy approximation when O(n*W) is too large
   (loses < 1 % value in the tests here).
4. Replace NN with Christofides, Or-opt or Lin-Kernighan; use 2-opt when the stop count is small (cheap) as it is ~6 % better.
5. Multi-vehicle assignment, time windows and traffic-dependent edge weights.

## Phase 5 - Results explanation and limitations
The prototype produces, for every trip, a packing list (weight and value), an ordered stop sequence, the full road path,
total km, drive-time schedule and a deadline check. All 9 unit tests pass (`outputs/test_log.txt`).

**Important limitation:** on the medium and large datasets a *single* van needs 21 / 158 trips, longer than the 2-48 h
deadline range, so most parcels are reported late (126 and 1990 late). This is a workload/fleet-size effect of the synthetic
data, not a routing error; it shows the planner correctly detects infeasible deadlines. The small dataset is fully on time.
Also: parcels must be loaded whole, NN gives no optimality guarantee, and results are for synthetic data, not real roads.

## Originality
All algorithms were implemented from scratch; the design couples the sorter to the knapsack (urgency window + urgency-aware
value) and the knapsack to the router (destinations become TSP stops), and the optimisation study measures each coupling.
