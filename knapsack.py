"""0/1 knapsack by dynamic programming, plus a greedy approximation for comparison."""


def knapsack_dp(weights, values, capacity, keep_table=False):
    """Classic bottom-up DP. O(n*W) time.
    best[w] = max value using the items seen so far with total weight <= w.
    A 'take' bit-table lets us reconstruct *which* parcels were chosen.
    Returns (best_value, chosen_indices, value_table_or_None)."""
    n = len(weights)
    best = [0] * (capacity + 1)
    take = [bytearray(capacity + 1) for _ in range(n)]
    table = [best[:]] if keep_table else None
    for i in range(n):
        wi, vi, row = weights[i], values[i], take[i]
        for w in range(capacity, wi - 1, -1):
            cand = best[w - wi] + vi
            if cand > best[w]:
                best[w] = cand
                row[w] = 1
        if keep_table:
            table.append(best[:])
    chosen, w = [], capacity
    for i in range(n - 1, -1, -1):
        if take[i][w]:
            chosen.append(i); w -= weights[i]
    chosen.reverse()
    return best[capacity], chosen, table


def knapsack_greedy(weights, values, capacity):
    """Approximation: take items by value/weight ratio. O(n log n), no optimality guarantee
    (guaranteed >= 1/2 OPT when the best single item is also considered)."""
    order = sorted(range(len(weights)), key=lambda i: values[i] / weights[i], reverse=True)
    total_w = total_v = 0
    chosen = []
    for i in order:
        if total_w + weights[i] <= capacity:
            chosen.append(i); total_w += weights[i]; total_v += values[i]
    single = max((i for i in range(len(weights)) if weights[i] <= capacity),
                 key=lambda i: values[i], default=None)
    if single is not None and values[single] > total_v:
        return values[single], [single]
    return total_v, sorted(chosen)
