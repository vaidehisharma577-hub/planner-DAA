"""Route ordering: nearest-neighbour TSP approximation, 2-opt refinement, exact brute force."""
import itertools


def tour_length(tour, D):
    """Closed tour: tour[0] is depot and we return to it."""
    return sum(D[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def nearest_neighbor(stops, D, start):
    """Greedy O(k^2): always drive to the closest unvisited stop. Tour includes start first."""
    todo = set(stops) - {start}
    tour, cur = [start], start
    while todo:
        nxt = min(todo, key=lambda s: (D[cur][s], s))
        tour.append(nxt); todo.remove(nxt); cur = nxt
    return tour


def two_opt(tour, D):
    """Local-search improvement (depot fixed at index 0)."""
    t, improved = tour[:], True
    while improved:
        improved = False
        for i in range(1, len(t) - 1):
            for j in range(i + 1, len(t)):
                a, b = t[i - 1], t[i]
                c, d = t[j], t[(j + 1) % len(t)]
                if D[a][c] + D[b][d] < D[a][b] + D[c][d] - 1e-9:
                    t[i:j + 1] = reversed(t[i:j + 1]); improved = True
    return t


def brute_force(stops, D, start):
    """Exact optimum, O(k!) - only for validating the approximation on tiny inputs."""
    others = [s for s in stops if s != start]
    best = min(itertools.permutations(others),
               key=lambda p: tour_length([start, *p], D))
    return [start, *best]
