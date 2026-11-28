"""Performance study: sorting, knapsack, Dijkstra/TSP scaling and end-to-end datasets.
Writes outputs/benchmark_results.json and PNG charts."""
import json
import math
import os
import random
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from courier.generator import make_dataset
from courier.graph import Graph
from courier.knapsack import knapsack_dp, knapsack_greedy
from courier.models import Parcel
from courier.planner import load_dataset, plan
from courier.sorting import insertion_sort, merge_sort, quick_sort
from courier.tsp import brute_force, nearest_neighbor, tour_length, two_opt

OUT = "outputs"
os.makedirs(OUT, exist_ok=True)


def timeit(fn, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        t = time.perf_counter(); r = fn(); best = min(best, time.perf_counter() - t)
    return best, r


def rand_parcels(n, seed=0):
    r = random.Random(seed)
    return [Parcel(f"P{i}", round(r.uniform(.5, 12), 1), r.choice([1, 2, 3]), round(r.uniform(2, 48), 1), 1)
            for i in range(n)]


def bench_sorting():
    sizes = [100, 500, 1000, 2000, 4000]
    res = {"sizes": sizes, "merge": [], "quick": [], "insertion": [], "timsort(builtin)": []}
    for n in sizes:
        ps = rand_parcels(n)
        res["merge"].append(timeit(lambda: merge_sort(ps, key=Parcel.sort_key))[0])
        res["quick"].append(timeit(lambda: quick_sort(ps, key=Parcel.sort_key))[0])
        res["insertion"].append(timeit(lambda: insertion_sort(ps, key=Parcel.sort_key), 1)[0])
        res["timsort(builtin)"].append(timeit(lambda: sorted(ps, key=Parcel.sort_key))[0])
    return res


def bench_knapsack(cap=1000):
    sizes = [20, 50, 100, 200, 400]
    res = {"sizes": sizes, "dp": [], "greedy": [], "dp_value": [], "greedy_value": [], "capacity": cap}
    for n in sizes:
        ps = rand_parcels(n, seed=n)
        w = [p.weight_units for p in ps]; v = [p.value for p in ps]
        t, (dv, _, _) = timeit(lambda: knapsack_dp(w, v, cap), 2)
        g, (gv, _) = timeit(lambda: knapsack_greedy(w, v, cap))
        res["dp"].append(t); res["greedy"].append(g); res["dp_value"].append(dv); res["greedy_value"].append(gv)
    return res


def bench_routing():
    ds = make_dataset(400, 10, seed=21)
    g = Graph(400)
    for e in ds["edges"]:
        g.add_edge(e["u"], e["v"], e["km"])
    sizes = [10, 20, 40, 80, 160, 320]
    res = {"stops": sizes, "dijkstra_all_pairs": [], "nn": [], "nn_2opt": [], "nn_km": [], "2opt_km": []}
    r = random.Random(3)
    for k in sizes:
        stops = [0] + r.sample(range(1, 400), k)
        g._cache.clear()
        t = time.perf_counter()
        D = {}
        for s in stops:
            ds_ = g.dijkstra(s, use_cache=False)[0]
            D[s] = {x: ds_[x] for x in stops}
        res["dijkstra_all_pairs"].append(time.perf_counter() - t)
        t, nn = timeit(lambda: nearest_neighbor(stops, D, 0))
        res["nn"].append(t)
        t2, opt2 = timeit(lambda: two_opt(nn, D), 1)
        res["nn_2opt"].append(t + t2)
        res["nn_km"].append(tour_length(nn, D)); res["2opt_km"].append(tour_length(opt2, D))
    # approximation ratio vs exact optimum
    ratios, ratios2 = [], []
    for _ in range(40):
        stops = [0] + r.sample(range(1, 400), 8)
        D = {}
        for s in stops:
            ds_ = g.dijkstra(s)[0]
            D[s] = {x: ds_[x] for x in stops}
        opt = tour_length(brute_force(stops, D, 0), D)
        nn = nearest_neighbor(stops, D, 0)
        ratios.append(tour_length(nn, D) / opt); ratios2.append(tour_length(two_opt(nn, D), D) / opt)
    res["ratio_nn"] = {"mean": sum(ratios) / 40, "max": max(ratios)}
    res["ratio_2opt"] = {"mean": sum(ratios2) / 40, "max": max(ratios2)}
    return res


def bench_pipeline():
    configs = {"baseline": dict(use_cache=False, resort_each_trip=True),
               "+dijkstra cache": dict(use_cache=True, resort_each_trip=True),
               "+sort once (optimised)": dict(use_cache=True, resort_each_trip=False)}
    res = {}
    for name in ("small", "medium", "large"):
        entry = {}
        for cname, kw in configs.items():
            ds, g, parcels = load_dataset(f"data/{name}.json")
            t = time.perf_counter()
            r = plan(ds, g, parcels, pool_size=60, **kw)
            entry[cname] = {"total_s": time.perf_counter() - t, "timing": r["timing"], "trips": len(r["trips"]),
                            "total_km": r["total_km"], "dijkstra_runs": g.dijkstra_calls,
                            "late": sum(len(x["late"]) for x in r["trips"]),
                            "parcels_planned": sum(len(x["parcels"]) for x in r["trips"])}
        entry["parcels"] = len(parcels); entry["nodes"] = g.n
        res[name] = entry
    return res


def line_chart(path, title, xs, series, xlabel, ylabel="time (ms)", logy=True, scale=1000):
    plt.figure(figsize=(7, 4.2))
    for lab, ys in series.items():
        plt.plot(xs, [y * scale for y in ys], marker="o", label=lab)
    if logy: plt.yscale("log")
    plt.xlabel(xlabel); plt.ylabel(ylabel); plt.title(title); plt.grid(alpha=.3, which="both"); plt.legend()
    plt.tight_layout(); plt.savefig(path, dpi=140); plt.close()


if __name__ == "__main__":
    print("sorting..."); s = bench_sorting()
    print("knapsack..."); k = bench_knapsack()
    print("routing..."); rt = bench_routing()
    print("pipeline..."); pl = bench_pipeline()
    json.dump({"sorting": s, "knapsack": k, "routing": rt, "pipeline": pl}, open(f"{OUT}/benchmark_results.json", "w"), indent=1)

    line_chart(f"{OUT}/chart_sorting.png", "Parcel sorting runtime", s["sizes"],
               {"merge sort": s["merge"], "quick sort": s["quick"], "insertion sort": s["insertion"],
                "built-in Timsort": s["timsort(builtin)"]}, "number of parcels")
    line_chart(f"{OUT}/chart_knapsack.png", f"Knapsack: DP vs greedy (capacity {k['capacity']} units)", k["sizes"],
               {"DP O(nW)": k["dp"], "greedy approx": k["greedy"]}, "parcels in pool")
    line_chart(f"{OUT}/chart_routing.png", "Routing runtime vs stops (400-node graph)", rt["stops"],
               {"Dijkstra (all stops)": rt["dijkstra_all_pairs"], "nearest neighbour": rt["nn"],
                "NN + 2-opt": rt["nn_2opt"]}, "delivery stops in trip")

    names = list(pl); steps = ["sorting", "knapsack_dp", "dijkstra", "tsp"]
    OPT = "+sort once (optimised)"
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    bottom = [0] * len(names)
    for st in steps:
        vals = [pl[n][OPT]["timing"].get(st, 0) * 1000 for n in names]
        ax[0].bar(names, vals, bottom=bottom, label=st); bottom = [b_ + v for b_, v in zip(bottom, vals)]
    ax[0].set_ylabel("time (ms)"); ax[0].set_title("End-to-end runtime by step (optimised)"); ax[0].legend()
    w = .26; x = list(range(len(names)))
    for k_, cname in enumerate(["baseline", "+dijkstra cache", OPT]):
        ax[1].bar([i + (k_ - 1) * w for i in x], [pl[n][cname]["total_s"] * 1000 for n in names], w, label=cname)
    ax[1].set_xticks(x); ax[1].set_xticklabels(names); ax[1].set_yscale("log")
    ax[1].set_title("Effect of optimisations (log scale)"); ax[1].set_ylabel("total time (ms)"); ax[1].legend()
    plt.tight_layout(); plt.savefig(f"{OUT}/chart_pipeline.png", dpi=140); plt.close()

    print(json.dumps({"ratio_nn": rt["ratio_nn"], "ratio_2opt": rt["ratio_2opt"]}))
    for n in names:
        for c in ("baseline", "+dijkstra cache", OPT):
            p = pl[n][c]
            print(n, pl[n]["parcels"], c, "trips", p["trips"], "km", p["total_km"], "ms", round(p["total_s"] * 1000, 1),
                  {a: round(v * 1000, 1) for a, v in p["timing"].items()}, "dij", p["dijkstra_runs"], "late", p["late"])
    print("greedy/DP value:", [round(g / d, 3) for g, d in zip(k["greedy_value"], k["dp_value"])])
    print("sort 4000:", {a: round(s[a][-1] * 1000, 1) for a in ("merge", "quick", "insertion", "timsort(builtin)")})
    print("knap 400:", round(k["dp"][-1] * 1000, 1), round(k["greedy"][-1] * 1000, 2))
    print("routing 320:", {a: round(rt[a][-1] * 1000, 1) for a in ("dijkstra_all_pairs", "nn", "nn_2opt")},
          "km", rt["nn_km"][-1], rt["2opt_km"][-1])
