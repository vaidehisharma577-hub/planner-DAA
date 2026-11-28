"""Weighted undirected customer/road graph (adjacency list) and Dijkstra."""
import heapq


class Graph:
    def __init__(self, n, names=None, coords=None):
        self.n = n
        self.adj = [[] for _ in range(n)]
        self.names = names or [str(i) for i in range(n)]
        self.coords = coords
        self._cache = {}
        self.dijkstra_calls = 0   # real (non-cached) runs, for the optimisation study

    def add_edge(self, u, v, w):
        self.adj[u].append((v, w)); self.adj[v].append((u, w))

    @property
    def edge_count(self):
        return sum(len(a) for a in self.adj) // 2

    def dijkstra(self, src, use_cache=True):
        """Binary-heap Dijkstra, O((V+E) log V). Returns (dist, prev)."""
        if use_cache and src in self._cache:
            return self._cache[src]
        self.dijkstra_calls += 1
        INF = float("inf")
        dist, prev = [INF] * self.n, [-1] * self.n
        dist[src] = 0.0
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in self.adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v], prev[v] = nd, u
                    heapq.heappush(pq, (nd, v))
        if use_cache:
            self._cache[src] = (dist, prev)
        return dist, prev

    @staticmethod
    def path(prev, src, dst):
        p = [dst]
        while p[-1] != src:
            p.append(prev[p[-1]])
        return p[::-1]
