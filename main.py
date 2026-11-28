"""Smart Courier Planner - command line demo.

Usage:  python main.py --data data/small.json [--pool 60] [--two-opt] [--show-trips 2] [--dp-demo]
"""
import argparse
import json
import os
import time

from courier.knapsack import knapsack_dp, knapsack_greedy
from courier.models import Parcel
from courier.planner import load_dataset, plan
from courier.sorting import merge_sort


def hr(title):
    print("\n" + "=" * 78 + f"\n{title}\n" + "=" * 78)


def dp_demo():
    hr("DP TABLE DEMO (toy instance: capacity 10 kg-units, 4 parcels)")
    w, v, names = [5, 4, 6, 3], [10, 40, 30, 50], ["A", "B", "C", "D"]
    best, idx, table = knapsack_dp(w, v, 10, keep_table=True)
    print("items  :", ", ".join(f"{n}(w={a},v={b})" for n, a, b in zip(names, w, v)))
    print("row\\cap " + " ".join(f"{c:>3}" for c in range(11)))
    for r, row in enumerate(table):
        print(f"{'none' if r == 0 else names[r-1]:>7} " + " ".join(f"{x:>3}" for x in row))
    print(f"optimal value = {best}, chosen = {[names[i] for i in idx]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/small.json")
    ap.add_argument("--pool", type=int, default=60, help="most-urgent parcels offered to the DP")
    ap.add_argument("--two-opt", action="store_true", help="refine NN route with 2-opt")
    ap.add_argument("--no-cache", action="store_true", help="disable Dijkstra memoisation")
    ap.add_argument("--show-trips", type=int, default=2)
    ap.add_argument("--dp-demo", action="store_true")
    ap.add_argument("--save", default=None, help="write full JSON plan to this path")
    a = ap.parse_args()

    ds, g, parcels = load_dataset(a.data)
    hr(f"DATASET '{ds['name']}': {len(parcels)} parcels, {g.n} nodes, {g.edge_count} roads, "
       f"van capacity {ds['vehicle_capacity_kg']} kg")

    hr("PHASE 2a - PRIORITISATION (merge sort: earliest deadline, then priority)")
    order = merge_sort(parcels, key=Parcel.sort_key)
    print(f"{'rank':>4} {'id':>6} {'deadline_h':>10} {'prio':>4} {'kg':>5} {'dest':>5} {'value':>5}")
    for r, p in enumerate(order[:10], 1):
        print(f"{r:>4} {p.pid:>6} {p.deadline_h:>10} {p.priority:>4} {p.weight_kg:>5} {p.dest:>5} {p.value:>5}")
    if len(order) > 10:
        print(f"  ... {len(order) - 10} more")
    if a.dp_demo:
        dp_demo()

    t0 = time.perf_counter()
    res = plan(ds, g, parcels, pool_size=a.pool, use_cache=not a.no_cache, use_2opt=a.two_opt)
    total = time.perf_counter() - t0
    name = lambda n: g.names[n]

    for trip in res["trips"][:a.show_trips]:
        hr(f"TRIP {trip['trip']} - packing plan (PHASE 2b: 0/1 knapsack DP)")
        by_id = {p.pid: p for p in parcels}
        print(f"loaded {len(trip['parcels'])} parcels, {trip['weight_kg']} kg of "
              f"{ds['vehicle_capacity_kg']} kg, total value {trip['value']}")
        for pid in trip["parcels"]:
            p = by_id[pid]
            print(f"   {pid}  {p.weight_kg:>5} kg  prio {p.priority}  due {p.deadline_h:>5} h  -> {name(p.dest)}")
        # greedy comparison on same pool
        pool = order[:a.pool]
        if trip["trip"] == 1:
            gv, _ = knapsack_greedy([p.weight_units for p in pool], [p.value for p in pool],
                                    int(round(ds["vehicle_capacity_kg"] * 10)))
            print(f"(for reference, greedy-by-ratio approximation on the same pool: value {gv} vs DP {trip['value']})")

        hr(f"TRIP {trip['trip']} - routing (PHASE 3: Dijkstra + nearest-neighbour TSP)")
        for leg in trip["legs"]:
            print(f"  {name(leg['from']):>6} -> {name(leg['to']):<6} {leg['km']:>6.2f} km   via "
                  + "-".join(name(x) for x in leg["path"]))
        print("delivery order :", " -> ".join(name(x) for x in [ds["depot"], *trip["stops"], ds["depot"]]))
        print(f"route length   : {trip['km']} km (NN before refinement: {trip['nn_km']} km)")
        print(f"time window    : {trip['start_h']} h -> {trip['end_h']} h; late deliveries: "
              f"{trip['late'] or 'none'}")

    hr("SUMMARY")
    n_load = sum(len(t["parcels"]) for t in res["trips"])
    print(f"trips: {len(res['trips'])}   parcels planned: {n_load}   undeliverable: {len(res['undeliverable'])}"
          f"   unplanned: {res['unplanned']}")
    print(f"total distance: {res['total_km']} km   late parcels: {sum(len(t['late']) for t in res['trips'])}")
    print(f"Dijkstra runs executed: {g.dijkstra_calls} (cache {'off' if a.no_cache else 'on'})")
    print("runtime by step (ms):")
    for k, v in res["timing"].items():
        print(f"   {k:<12} {v*1000:>9.2f}")
    print(f"   {'TOTAL':<12} {total*1000:>9.2f}")
    if a.save:
        os.makedirs(os.path.dirname(a.save) or ".", exist_ok=True)
        with open(a.save, "w") as f:
            json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
