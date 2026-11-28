"""Sorting algorithms used to prioritise parcels (all implemented from scratch)."""


def merge_sort(items, key=lambda x: x):
    """Stable O(n log n) merge sort - the algorithm selected for production use."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left, right = merge_sort(items[:mid], key), merge_sort(items[mid:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:]); out.extend(right[j:])
    return out


def insertion_sort(items, key=lambda x: x):
    """O(n^2) baseline."""
    a = list(items)
    for i in range(1, len(a)):
        cur, k = a[i], key(a[i])
        j = i - 1
        while j >= 0 and key(a[j]) > k:
            a[j + 1] = a[j]; j -= 1
        a[j + 1] = cur
    return a


def quick_sort(items, key=lambda x: x):
    """Average O(n log n), not stable (median-of-three pivot, iterative stack)."""
    a = list(items)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        mid = (lo + hi) // 2
        pivot = sorted([a[lo], a[mid], a[hi]], key=key)[1]
        pk = key(pivot)
        i, j = lo, hi
        while i <= j:
            while key(a[i]) < pk: i += 1
            while key(a[j]) > pk: j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]; i += 1; j -= 1
        stack.append((lo, j)); stack.append((i, hi))
    return a
