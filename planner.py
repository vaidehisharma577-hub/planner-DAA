"""Integrated pipeline: sort -> knapsack DP -> Dijkstra -> NN TSP -> schedule."""
import json
import time
from collections import defaultdict

from .graph import Graph
from .knapsack import knapsack_dp
from .models import Parcel
from .sorting import merge_sort
from .tsp import nearest_neighbor, tour_length, two_opt


def load_dataset(path):
    with open(path) as f:
        ds = json.load(f)
    g = Graph(len(ds["nodes"]), [n["name"] for n in ds["nodes"]], [(n["x"], n["y"]) for n in ds["nodes"]])
    for e in ds["edges"]:
        g.add_edge(e["u"], e["v"], e["km"])
    parcels = [Parcel(p["id"], p["weight_kg"], p["priority"], p["deadline_h"], p["dest"]) for p in ds["parcels"]]
    return ds, g, parcels


def plan(ds, graph, parcels, pool_size=60, use_cache=True, use_2opt=False,
         speed_kmh=30.0, service_min=5.0, max_trips=None, resort_each_trip=False):
    """Plan trips until every deliverable parcel is assigned (or max_trips reached)."""
    cap = int(round(ds["vehicle_capacity_kg"] * 10))
    depot = ds["depot"]
    T = defaultdict(float)
    # parcels heavier than the van can never be loaded
    undeliverable = [p for p in parcels if p.weight_units > cap]
    remaining = [p for p in parcels if p.weight_units <= cap]
    trips, clock = [], 0.0
    t = time.perf_counter()
    ordered = merge_sort(remaining, key=Parcel.sort_key)                           # Phase 2a
    T["sorting"] += time.perf_counter() - t
    while remaining and (max_trips is None or len(trips) < max_trips):
        if resort_each_trip:      # baseline behaviour; unnecessary because removing items keeps order
            t = time.perf_counter()
            ordered = merge_sort(remaining, key=Parcel.sort_key)
            T["sorting"] += time.perf_counter() - t

        pool = ordered[:pool_size]          # most urgent window is offered to the DP
        t = time.perf_counter()
        best, idx, _ = knapsack_dp([p.weight_units for p in pool], [p.value for p in pool], cap)  # Phase 2b
        T["knapsack_dp"] += time.perf_counter() - t
        load = [pool[i] for i in idx]

        stops = sorted({p.dest for p in load})
        nodes = [depot] + stops
        t = time.perf_counter()
        D, PREV = {}, {}
        for s in nodes:                                                            # Phase 3a
            dist, prev = graph.dijkstra(s, use_cache=use_cache)
            D[s] = {x: dist[x] for x in nodes}; PREV[s] = prev
        T["dijkstra"] += time.perf_counter() - t

        t = time.perf_counter()
        tour = nearest_neighbor(nodes, D, depot)                                   # Phase 3b
        nn_len = tour_length(tour, D)
        if use_2opt:
            tour = two_opt(tour, D)
        T["tsp"] += time.perf_counter() - t
        length = tour_length(tour, D)

        full, legs = [depot], []
        closed = tour + [depot]
        for a, b in zip(closed, closed[1:]):
            seg = Graph.path(PREV[a], a, b)
            legs.append({"from": a, "to": b, "km": round(D[a][b], 2), "path": seg})
            full += seg[1:]

        now, late, arrivals = clock, [], {}          # schedule + deadline check
        for leg in legs:
            now += leg["km"] / speed_kmh
            if leg["to"] != depot:
                arrivals[leg["to"]] = now
                late += [p.pid for p in load if p.dest == leg["to"] and now > p.deadline_h]
                now += service_min / 60
        trips.append({"trip": len(trips) + 1, "parcels": [p.pid for p in load],
                      "weight_kg": round(sum(p.weight_kg for p in load), 1), "value": best,
                      "stops": tour[1:], "legs": legs, "full_path": full,
                      "nn_km": round(nn_len, 2), "km": round(length, 2),
                      "start_h": round(clock, 2), "end_h": round(now, 2),
                      "arrivals": {k: round(x, 2) for k, x in arrivals.items()}, "late": late})
        clock = now
        loaded = {p.pid for p in load}
        remaining = [p for p in remaining if p.pid not in loaded]
        ordered = [p for p in ordered if p.pid not in loaded]
    return {"trips": trips, "undeliverable": [p.pid for p in undeliverable],
            "unplanned": len(remaining), "timing": dict(T),
            "total_km": round(sum(t["km"] for t in trips), 2)}
