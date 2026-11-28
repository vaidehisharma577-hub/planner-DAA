"""Route map + output-trace 'screenshots' (rendered from real program output)."""
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from courier.planner import load_dataset, plan


def route_map(dataset, out, trip_no=1):
    ds, g, parcels = load_dataset(dataset)
    res = plan(ds, g, parcels, max_trips=trip_no)
    trip = res["trips"][trip_no - 1]
    fig, ax = plt.subplots(figsize=(7.5, 7))
    for u in range(g.n):
        for v, _ in g.adj[u]:
            if u < v:
                ax.plot(*zip(g.coords[u], g.coords[v]), color="#cccccc", lw=.8, zorder=1)
    xs, ys = zip(*g.coords)
    ax.scatter(xs, ys, s=25, color="#7a8aa0", zorder=2)
    path = trip["full_path"]
    for a, b in zip(path, path[1:]):
        ax.annotate("", xy=g.coords[b], xytext=g.coords[a],
                    arrowprops=dict(arrowstyle="->", color="#d6451f", lw=1.8), zorder=3)
    for k, s in enumerate(trip["stops"], 1):
        ax.scatter(*g.coords[s], s=130, color="#1f77b4", zorder=4)
        ax.text(g.coords[s][0], g.coords[s][1], str(k), color="white", ha="center", va="center", fontsize=8, zorder=5)
        ax.text(g.coords[s][0] + .2, g.coords[s][1] + .2, g.names[s], fontsize=8)
    ax.scatter(*g.coords[0], marker="s", s=170, color="#2ca02c", zorder=4)
    ax.text(g.coords[0][0] + .25, g.coords[0][1] - .5, "Depot", fontsize=9, color="#2ca02c", weight="bold")
    ax.set_title(f"Trip {trip_no} route - '{ds['name']}' dataset: {trip['km']} km, {len(trip['stops'])} stops")
    ax.set_aspect("equal"); ax.grid(alpha=.2)
    plt.tight_layout(); plt.savefig(out, dpi=140); plt.close()


def terminal_shot(cmd, out, title, max_lines=48):
    text = subprocess.run(cmd, capture_output=True, text=True).stdout.strip("\n")
    lines = text.split("\n")[:max_lines]
    fig = plt.figure(figsize=(11, 0.2 * len(lines) + 0.9), facecolor="#1e1e1e")
    fig.text(0.01, 0.985, f"$ {title}", color="#9cdcfe", family="monospace", fontsize=9, va="top")
    fig.text(0.01, 0.94, "\n".join(lines), color="#d4d4d4", family="monospace", fontsize=8, va="top", linespacing=1.25)
    plt.savefig(out, dpi=120, facecolor=fig.get_facecolor()); plt.close()


if __name__ == "__main__":
    py = sys.executable
    route_map("data/small.json", "outputs/route_map_small.png")
    route_map("data/medium.json", "outputs/route_map_medium.png")
    terminal_shot([py, "main.py", "--data", "data/small.json", "--dp-demo", "--show-trips", "1"],
                  "outputs/screenshot_small_run_1.png", "python main.py --data data/small.json --dp-demo --show-trips 1", 34)
    # second half of the same trace
    full = subprocess.run([py, "main.py", "--data", "data/small.json", "--dp-demo", "--show-trips", "1"],
                          capture_output=True, text=True).stdout.strip("\n").split("\n")
    open("outputs/trace_small.txt", "w").write("\n".join(full) + "\n")
    terminal_shot([py, "main.py", "--data", "data/medium.json", "--show-trips", "1", "--two-opt"],
                  "outputs/screenshot_medium_run.png", "python main.py --data data/medium.json --two-opt --show-trips 1", 60)
    terminal_shot([py, "-m", "unittest", "discover", "-s", "tests", "-v"],
                  "outputs/screenshot_tests.png", "python -m unittest discover -s tests -v", 20) if False else None
