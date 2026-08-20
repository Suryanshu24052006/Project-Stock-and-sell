"""
Correlation graph + minimum spanning tree, applied as a diversification
heuristic: build a complete graph over a stock set with edge weight
|Pearson correlation| between daily returns, then run Prim's algorithm
to find the spanning tree of least total correlation.

This is a heuristic, not a full Modern Portfolio Theory optimizer -- it
answers "which single edges connect this stock set with the least
redundancy", not "what is the risk-optimal weighting". Framed as an
O(V^2) Prim's (array-based, no heap) since demo-scale portfolios are a
handful to a few dozen names, where O(V^2) beats a heap's bookkeeping.
"""
import math
from typing import Dict, List, Optional, Tuple


def daily_returns(prices: List[float]) -> List[float]:
    """Simple day-over-day returns; len(result) == len(prices) - 1.

    A zero or negative price used to raise a bare ZeroDivisionError from
    deep inside a comprehension. A price tape with a zero in it is bad
    input, so say so plainly and point at the offending day."""
    for i, p in enumerate(prices):
        if p <= 0:
            raise ValueError(
                f"price at index {i} is {p}; prices must be strictly positive"
            )
    return [(prices[i] - prices[i - 1]) / prices[i - 1] for i in range(1, len(prices))]


def pearson_correlation(a: List[float], b: List[float]) -> float:
    """Pearson correlation coefficient, clamped to [-1, 1].

    Two guards that were missing: unequal-length series used to index off
    the end of the shorter one (IndexError, or worse, a silently truncated
    correlation), and a series of fewer than two points used to divide by
    zero. Correlation of fewer than two observations is undefined."""
    if len(a) != len(b):
        raise ValueError(
            f"series must be the same length, got {len(a)} and {len(b)}"
        )
    n = len(a)
    if n < 2:
        raise ValueError(
            f"need at least 2 observations to correlate, got {n}"
        )
    mean_a, mean_b = sum(a) / n, sum(b) / n
    cov = sum((a[i] - mean_a) * (b[i] - mean_b) for i in range(n))
    std_a = math.sqrt(sum((x - mean_a) ** 2 for x in a))
    std_b = math.sqrt(sum((x - mean_b) ** 2 for x in b))
    if std_a == 0 or std_b == 0:
        # A flat series has no variance to correlate against; 0.0 is the
        # conventional "no linear relationship" answer.
        return 0.0
    # Floating-point error can push a perfect correlation to 1.0000000002,
    # which then reads as an out-of-domain coefficient downstream.
    return max(-1.0, min(1.0, cov / (std_a * std_b)))


def compute_correlation_matrix(returns: Dict[str, List[float]]) -> Dict[Tuple[str, str], float]:
    """Pairwise correlation for every (i < j) pair, keyed in insertion order."""
    symbols = list(returns.keys())
    corr: Dict[Tuple[str, str], float] = {}
    for i in range(len(symbols)):
        for j in range(i + 1, len(symbols)):
            a, b = symbols[i], symbols[j]
            corr[(a, b)] = pearson_correlation(returns[a], returns[b])
    return corr


def build_diversification_tree(
    symbols: List[str], correlation: Dict[Tuple[str, str], float]
) -> List[Tuple[str, str, float]]:
    """
    Prim's algorithm, O(V^2): repeatedly attach the not-yet-visited stock
    with the smallest |correlation| to anything already in the tree.
    Returns a list of (stock_a, stock_b, |correlation|) edges, len == n-1.

    Two correctness fixes over the first pass:

    * A missing pair used to fall back to `correlation.get(key, 0.0)`.
      Zero is the *most attractive* weight in a minimum spanning tree, so
      an incomplete correlation matrix didn't degrade the answer -- it
      inverted it, and Prim's happily built a tree entirely out of the
      pairs it knew nothing about. An absent pair is now an error.
    * A duplicated symbol used to survive into `visited`/`remaining` and
      produce a self-loop edge ('A', 'A', 0.0), which is not an edge and
      leaves the tree one real connection short.
    """
    if len(set(symbols)) != len(symbols):
        dupes = sorted({s for s in symbols if symbols.count(s) > 1})
        raise ValueError(f"duplicate symbols in input: {', '.join(dupes)}")

    def weight(u: str, v: str) -> float:
        if (u, v) in correlation:
            return abs(correlation[(u, v)])
        if (v, u) in correlation:
            return abs(correlation[(v, u)])
        raise KeyError(f"no correlation recorded for the pair ({u}, {v})")

    if len(symbols) < 2:
        return []

    visited = [symbols[0]]
    remaining = set(symbols[1:])
    edges: List[Tuple[str, str, float]] = []

    while remaining:
        best: Optional[Tuple[str, str, float]] = None
        # `visited` is a list, not a set, so ties break deterministically
        # by insertion order instead of by whatever the set happens to
        # hash to that run.
        for u in visited:
            for v in sorted(remaining):
                w = weight(u, v)
                if best is None or w < best[2]:
                    best = (u, v, w)
        assert best is not None  # remaining is non-empty, so is visited
        edges.append(best)
        visited.append(best[1])
        remaining.remove(best[1])

    return edges
