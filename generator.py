"""Synthetic dataset generator (deterministic via seed)."""
import json
import math
import random


def make_dataset(n_nodes, n_parcels, seed=1, capacity_kg=60.0, area=20.0, name="dataset"):
    rng = random.Random(seed)
    pts = [(area / 2, area / 2)] + [(rng.uniform(0, area), rng.uniform(0, area)) for _ in range(n_nodes - 1)]
    edges = {}

    def add(i, j):
        key = (min(i, j), max(i, j))
        if key not in edges:
            d = math.dist(pts[i], pts[j])
            edges[key] = round(d * rng.uniform(1.0, 1.3), 2)   # road >= straight line

    for i in range(1, n_nodes):                       # guarantees connectivity
        add(i, min(range(i), key=lambda j: math.dist(pts[i], pts[j])))
    for i in range(n_nodes):                          # local roads: 3 nearest neighbours
        for j in sorted((j for j in range(n_nodes) if j != i), key=lambda j: math.dist(pts[i], pts[j]))[:3]:
            add(i, j)
    parcels = []
    for k in range(n_parcels):
        parcels.append({"id": f"P{k+1:04d}", "weight_kg": round(rng.uniform(0.5, 12), 1),
                        "priority": rng.choices([1, 2, 3], [.5, .3, .2])[0],
                        "deadline_h": round(rng.uniform(2, 48), 1),
                        "dest": rng.randint(1, n_nodes - 1)})
    return {"name": name, "vehicle_capacity_kg": capacity_kg, "depot": 0,
            "nodes": [{"id": i, "name": "Depot" if i == 0 else f"C{i}", "x": round(p[0], 2), "y": round(p[1], 2)}
                      for i, p in enumerate(pts)],
            "edges": [{"u": u, "v": v, "km": w} for (u, v), w in sorted(edges.items())],
            "parcels": parcels}


def save(ds, path):
    with open(path, "w") as f:
        json.dump(ds, f, indent=1)


if __name__ == "__main__":
    for nm, nn, npcl, cap, seed in [("small", 12, 15, 40, 7), ("medium", 60, 200, 60, 11), ("large", 300, 2000, 80, 13)]:
        save(make_dataset(nn, npcl, seed, cap, name=nm), f"data/{nm}.json")
        print("wrote", nm)
