# Smart Courier Planner (prototype)

Generates **an ordered delivery route and an optimised packing plan** from a list of parcels and a road graph.
It integrates four algorithm families, all implemented from scratch in pure Python:

| Family | Implementation | File |
|---|---|---|
| Sorting | merge sort (used), quick sort, insertion sort (benchmarks) | `courier/sorting.py` |
| Dynamic programming | 0/1 knapsack with item reconstruction (+ greedy approximation) | `courier/knapsack.py` |
| Graph algorithms | adjacency-list graph, heap-based Dijkstra with path rebuild | `courier/graph.py` |
| Approximation | nearest-neighbour TSP, 2-opt refinement, brute-force checker | `courier/tsp.py` |

## Run it
Requires Python 3.9+; only `matplotlib` is needed (for charts).
```bash
pip install -r requirements.txt
python -m courier.generator                       # (re)create data/small|medium|large.json
python main.py --data data/small.json --dp-demo   # full trace with DP table
python main.py --data data/medium.json --two-opt --show-trips 3
python main.py --data data/large.json --show-trips 1 --save outputs/plan_large.json
python -m unittest discover -s tests -v           # 9 correctness tests
python benchmark.py                               # runtime study + charts in outputs/
python visualize.py                               # route maps + output screenshots
```
CLI options: `--pool N` (urgent window offered to DP, default 60), `--two-opt`, `--no-cache`, `--show-trips K`, `--save FILE`.

## Layout
```
main.py            CLI pipeline demo          benchmark.py   runtime experiments
visualize.py       route maps / screenshots   courier/       algorithms + planner
data/              small(15 parcels) medium(200) large(2000) JSON datasets
tests/test_all.py  unit tests                 docs/DESIGN.md Phase 1 design
docs/REPORT.md     Phases 2-5 results         outputs/       charts, maps, traces, screenshots
```
Custom data: copy the JSON schema in `data/small.json` (nodes, edges, parcels, `vehicle_capacity_kg`).

## Evidence in `outputs/`
`screenshot_small_run_1/2.png`, `screenshot_medium_run.png` (program output), `trace_*.txt` (raw text),
`route_map_small.png`, `route_map_medium.png`, `chart_sorting.png`, `chart_knapsack.png`, `chart_routing.png`,
`chart_pipeline.png`, `benchmark_results.json`, `test_log.txt`.

> Note: the "screenshots" are PNG renderings of the real program output produced by `visualize.py`. Run the commands
> above in your own terminal and replace them with native screenshots if your submission requires it.
