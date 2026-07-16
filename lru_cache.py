"""
Fenwick tree / Binary Indexed Tree.

Applied here as a portfolio NAV (net asset value) ledger: each day's
value change is a point update, and "what changed between day X and
day Y" is a range-sum query. Both run in O(log n), versus O(n) for a
naive running total when the range is large and updates are frequent.
"""
from typing import List


class FenwickTree:
    def __init__(self, size: int):
        self.n = size
        self.tree: List[float] = [0.0] * (size + 1)

    def update(self, i: int, delta: float) -> None:
        """Add `delta` at 0-indexed position i. O(log n)."""
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & (-i)

    def prefix_sum(self, i: int) -> float:
        """Sum of positions [0, i] inclusive, 0-indexed. O(log n)."""
        i += 1
        total = 0.0
        while i > 0:
            total += self.tree[i]
            i -= i & (-i)
        return total

    def range_sum(self, left: int, right: int) -> float:
        """Sum of positions [left, right] inclusive, 0-indexed. O(log n)."""
        if left <= 0:
            return self.prefix_sum(right)
        return self.prefix_sum(right) - self.prefix_sum(left - 1)
