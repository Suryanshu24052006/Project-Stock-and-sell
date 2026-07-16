"""
Bounded top-k selection with a min-heap -- O(n log k) instead of an
O(n log n) full sort, applied as a top gainers/losers leaderboard.
"""
import heapq
from typing import Dict, List, Tuple


def top_gainers(stocks: Dict[str, float], k: int) -> List[Tuple[str, float]]:
    """Top-k by value, largest first, keeping only a size-k min-heap."""
    heap: List[Tuple[float, str]] = []
    for symbol, pct_change in stocks.items():
        if len(heap) < k:
            heapq.heappush(heap, (pct_change, symbol))
        elif pct_change > heap[0][0]:
            heapq.heapreplace(heap, (pct_change, symbol))
    return sorted(((s, p) for p, s in heap), key=lambda x: -x[1])


def top_losers(stocks: Dict[str, float], k: int) -> List[Tuple[str, float]]:
    """Reuses top_gainers on negated values, then flips the sign back."""
    negated = {s: -p for s, p in stocks.items()}
    return [(s, -p) for s, p in top_gainers(negated, k)]
