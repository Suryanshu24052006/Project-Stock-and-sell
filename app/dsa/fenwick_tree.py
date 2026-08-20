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
        if size < 0:
            raise ValueError(f"size must be non-negative, got {size}")
        self.n = size
        self.tree: List[float] = [0.0] * (size + 1)

    def _check_index(self, i: int, name: str = "index") -> None:
        if not 0 <= i < self.n:
            raise IndexError(
                f"{name}={i} out of range for a tree of size {self.n}"
            )

    def update(self, i: int, delta: float) -> None:
        """
        Add `delta` at 0-indexed position i. O(log n).

        The bounds check is load-bearing, not decoration. A negative i
        used to spin forever: the walk advances by `i += i & (-i)`, which
        for i <= 0 lands on 0 and stays there, so the `while i <= self.n`
        guard never fails. An i past the end used to be silently dropped,
        losing ledger data with no error at all.
        """
        self._check_index(i)
        i += 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & (-i)

    def prefix_sum(self, i: int) -> float:
        """
        Sum of positions [0, i] inclusive, 0-indexed. O(log n).
        i == -1 is allowed and denotes the empty prefix, which is 0.0.
        """
        if i == -1:
            return 0.0
        self._check_index(i)
        i += 1
        total = 0.0
        while i > 0:
            total += self.tree[i]
            i -= i & (-i)
        return total

    def range_sum(self, left: int, right: int) -> float:
        """
        Sum of positions [left, right] inclusive, 0-indexed. O(log n).

        A reversed range used to return a silently wrong number rather
        than complaining, which made an inverted NAV query look like a
        real (and usually negative) result.
        """
        self._check_index(left, "left")
        self._check_index(right, "right")
        if left > right:
            raise ValueError(f"left ({left}) must be <= right ({right})")
        return self.prefix_sum(right) - self.prefix_sum(left - 1)

    def total(self) -> float:
        """Sum of the whole ledger. O(log n)."""
        return 0.0 if self.n == 0 else self.prefix_sum(self.n - 1)
