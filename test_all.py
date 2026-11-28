import itertools
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from courier.generator import make_dataset
from courier.graph import Graph
from courier.knapsack import knapsack_dp, knapsack_greedy
from courier.models import Parcel
from courier.sorting import insertion_sort, merge_sort, quick_sort
from courier.tsp import brute_force, nearest_neighbor, tour_length, two_opt
from courier.planner import plan
import json, tempfile


def build(ds):
    g = Graph(len(ds["nodes"]))
    for e in ds["edges"]:
        g.add_edge(e["u"], e["v"], e["km"])
    return g, [Parcel(p["id"], p["weight_kg"], p["priority"], p["deadline_h"], p["dest"]) for p in ds["parcels"]]


class Sorting(unittest.TestCase):
    def test_match_builtin(self):
        r = random.Random(1)
        for n in (0, 1, 2, 17, 300):
            a = [r.randint(0, 50) for _ in range(n)]
            for f in (merge_sort, insertion_sort, quick_sort):
                self.assertEqual(f(a), sorted(a))

    def test_merge_sort_stable(self):
        a = [(1, "a"), (0, "b"), (1, "c"), (0, "d")]
        self.assertEqual(merge_sort(a, key=lambda x: x[0]), [(0, "b"), (0, "d"), (1, "a"), (1, "c")])


class Knapsack(unittest.TestCase):
    def test_dp_equals_bruteforce(self):
        r = random.Random(2)
        for _ in range(60):
            n = r.randint(1, 9)
            w = [r.randint(1, 9) for _ in range(n)]; v = [r.randint(1, 30) for _ in range(n)]
            cap = r.randint(1, 25)
            best = max(sum(v[i] for i in c) for k in range(n + 1) for c in itertools.combinations(range(n), k)
                       if sum(w[i] for i in c) <= cap)
            val, chosen, _ = knapsack_dp(w, v, cap)
            self.assertEqual(val, best)
            self.assertEqual(sum(v[i] for i in chosen), val)
            self.assertLessEqual(sum(w[i] for i in chosen), cap)

    def test_greedy_is_feasible_and_not_better(self):
        r = random.Random(3)
        for _ in range(60):
            n = r.randint(1, 12)
            w = [r.randint(1, 9) for _ in range(n)]; v = [r.randint(1, 30) for _ in range(n)]
            cap = r.randint(1, 30)
            gv, gi = knapsack_greedy(w, v, cap)
            self.assertLessEqual(sum(w[i] for i in gi), cap)
            self.assertLessEqual(gv, knapsack_dp(w, v, cap)[0])


class Routing(unittest.TestCase):
    def setUp(self):
        self.ds = make_dataset(25, 40, seed=5)
        self.g, self.parcels = build(self.ds)

    def test_dijkstra_vs_floyd_warshall(self):
        n = self.g.n; INF = float("inf")
        fw = [[0 if i == j else INF for j in range(n)] for i in range(n)]
        for u in range(n):
            for v, w in self.g.adj[u]:
                fw[u][v] = min(fw[u][v], w)
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    if fw[i][k] + fw[k][j] < fw[i][j]:
                        fw[i][j] = fw[i][k] + fw[k][j]
        for s in (0, 7, 20):
            dist, prev = self.g.dijkstra(s)
            for t in range(n):
                self.assertAlmostEqual(dist[t], fw[s][t], places=6)
            p = Graph.path(prev, s, 13)
            self.assertEqual((p[0], p[-1]), (s, 13))

    def test_tsp(self):
        r = random.Random(4)
        for _ in range(10):
            stops = [0] + r.sample(range(1, 25), 6)
            D = {s: dict(zip(range(25), self.g.dijkstra(s)[0])) for s in stops}
            nn = nearest_neighbor(stops, D, 0)
            self.assertEqual(sorted(nn), sorted(stops))
            opt = tour_length(brute_force(stops, D, 0), D)
            self.assertGreaterEqual(tour_length(nn, D) + 1e-9, opt)
            self.assertLessEqual(tour_length(two_opt(nn, D), D), tour_length(nn, D) + 1e-9)


class Pipeline(unittest.TestCase):
    def test_all_parcels_planned_once_within_capacity(self):
        ds = make_dataset(30, 120, seed=9, capacity_kg=50)
        g, parcels = build(ds)
        res = plan(ds, g, parcels, pool_size=40)
        ids = [pid for t in res["trips"] for pid in t["parcels"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids) + len(res["undeliverable"]), len(parcels))
        for t in res["trips"]:
            self.assertLessEqual(t["weight_kg"], 50 + 1e-6)
            self.assertEqual(t["full_path"][0], 0); self.assertEqual(t["full_path"][-1], 0)

    def test_cache_does_not_change_result(self):
        ds = make_dataset(30, 80, seed=10)
        g1, p1 = build(ds); g2, p2 = build(ds)
        a = plan(ds, g1, p1, use_cache=True); b = plan(ds, g2, p2, use_cache=False)
        self.assertEqual(a["total_km"], b["total_km"])
        self.assertLess(g1.dijkstra_calls, g2.dijkstra_calls)

    def test_oversize_parcel_flagged(self):
        ds = make_dataset(10, 5, seed=1, capacity_kg=20)
        ds["parcels"][0]["weight_kg"] = 99
        g, parcels = build(ds)
        self.assertEqual(plan(ds, g, parcels)["undeliverable"], [ds["parcels"][0]["id"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
