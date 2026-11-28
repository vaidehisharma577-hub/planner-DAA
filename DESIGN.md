# Phase 1 - Problem Design and Planning

## 1. Problem statement
A courier van starts at a **depot** with a set of waiting parcels. The van has a **weight capacity**, so it cannot
carry everything at once. For every trip the system must decide
1. **which parcels go first** (prioritisation),
2. **which subset to load** (best use of limited capacity),
3. **how to drive between the customers** (shortest roads, sensible visiting order),

and repeat until no parcel is left. Because step 2 and 3 are individually hard (0/1 knapsack and TSP are
NP-hard / pseudo-polynomial), we combine an exact DP, an exact shortest-path algorithm and an approximation.

## 2. Data design
| Entity | Attributes | Notes |
|---|---|---|
| Parcel | `id, weight_kg, priority (1-3), deadline_h, dest` | `weight_units = round(kg*10)` (integer for DP); `value = 10*priority + 2*max(0, 24-deadline_h)` |
| Customer/Depot node | `id, name, x, y` | node 0 is the depot |
| Road (edge) | `u, v, km` | undirected, positive weights, road length >= straight-line distance |
| Vehicle | `vehicle_capacity_kg`, speed 30 km/h, 5 min service per stop | |

Graph format: **adjacency list** (`list[list[(neighbour, km)]]`) - the graph is sparse (about 3 roads per node), so
this uses O(V+E) memory and suits Dijkstra. Datasets are JSON files in `data/` (nodes, edges, parcels, capacity).

## 3. Algorithm selection and justification
| Step | Algorithm | Why this one | Complexity |
|---|---|---|---|
| Prioritise | **Merge sort** on `(deadline, -priority, id)` | stable, guaranteed O(n log n), no bad worst case; compared with quick sort, insertion sort and Python's Timsort | O(n log n) |
| Pack the van | **0/1 knapsack, dynamic programming** | exact optimum; parcels cannot be split; integer weights make the table small | O(n*W) |
| Shortest roads | **Dijkstra** (binary heap) | all road lengths are positive; sparse graph | O((V+E) log V) per source |
| Visiting order | **Nearest-neighbour TSP** (+ optional 2-opt) | TSP is NP-hard; NN is a fast approximation; 2-opt improves it; brute force validates it on small cases | NN O(k^2), 2-opt O(k^2)/pass |
| Reference baselines | greedy knapsack (value/weight), brute-force TSP | used only to measure approximation quality | |

## 4. How the pieces work together
```
                parcels.json + graph.json
                          |
                          v
     +---------------------------------------------+
     | 1. SORT   merge sort by deadline, priority  |  -> ordered parcel list
     +---------------------------------------------+
                          | most urgent `pool` parcels
                          v
     +---------------------------------------------+
     | 2. PACK   0/1 knapsack DP (cap = van kg)    |  -> parcels for this trip
     +---------------------------------------------+
                          | set of destination nodes
                          v
     +---------------------------------------------+
     | 3. GRAPH  Dijkstra from depot + every stop  |  -> distance matrix + paths
     +---------------------------------------------+
                          |
                          v
     +---------------------------------------------+
     | 4. ROUTE  nearest-neighbour TSP (+2-opt)    |  -> stop order, route length
     +---------------------------------------------+
                          |
                          v
     +---------------------------------------------+
     | 5. SCHEDULE  drive times, deadline check    |  -> trip report
     +---------------------------------------------+
                          | remove loaded parcels, repeat
                          +------> next trip until no parcels remain
```
Sorting feeds the knapsack by choosing the *window* of most urgent parcels (default 60); the knapsack's value
function also contains the urgency, so urgent parcels win capacity conflicts. The destinations of the chosen
parcels are exactly the stops that Dijkstra and the TSP heuristic need.

## 5. Assumptions
Single van; all parcels available at time 0; speed constant at 30 km/h; deadlines are hours since the start of the day;
parcels heavier than the van are reported as *undeliverable*; roads are undirected.
