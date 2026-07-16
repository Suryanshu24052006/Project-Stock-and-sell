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
from typing import Dict, List, Tuple


def daily_returns(prices: List[float]) -> List[float]:
    return [(prices[i] - prices[i - 1]) / prices[i - 1] for i in range(1, len(prices))]


def pearson_correlation(a: List[float], b: List[float]) -> float:
    n = len(a)
    mean_a, mean_b = sum(a) / n, sum(b) / n
    cov = sum((a[i] - mean_a) * (b[i] - mean_b) for i in range(n))
    std_a = math.sqrt(sum((x - mean_a) ** 2 for x in a))
    std_b = math.sqrt(sum((x - mean_b) ** 2 for x in b))
    if std_a == 0 or std_b == 0:
        return 0.0
    return cov / (std_a * std_b)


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
    """

    def weight(u: str, v: str) -> float:
        key = (u, v) if (u, v) in correlation else (v, u)
        return abs(correlation.get(key, 0.0))

    if len(symbols) < 2:
        return []

    visited = {symbols[0]}
    remaining = set(symbols[1:])
    edges: List[Tuple[str, str, float]] = []

    while remaining:
        best = None
        for u in visited:
            for v in remaining:
                w = weight(u, v)
                if best is None or w < best[2]:
                    best = (u, v, w)
        edges.append(best)
        visited.add(best[1])
        remaining.remove(best[1])

    return edges
