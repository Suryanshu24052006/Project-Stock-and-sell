"""
Two-constraint 0/1 knapsack, applied to portfolio allocation.

Given a set of candidate stocks (each with a cost and a risk weight) and
a budget plus a risk ceiling, choose the subset that maximises total
expected return without breaching either constraint. This is the classic
0/1 knapsack extended with a second capacity dimension.

Cost, risk and budget are small abstract units rather than raw currency,
which keeps the DP table (O(n * budget * risk_limit)) tiny and exact for
demo-scale inputs -- see the API layer for the enforced caps. A
production system would discretise real budgets into buckets instead.
"""
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class StockOption:
    symbol: str
    cost: int
    risk: int
    expected_return: float


def optimize_portfolio(
    stocks: List[StockOption], budget: int, risk_limit: int
) -> Tuple[float, List[str]]:
    """
    dp[i][b][r] = best expected return using the first i stocks with
    budget <= b and risk <= r. A parallel `take` table records whether
    stock i was used to reach dp[i][b][r], which sidesteps the float
    equality problems that come from reconstructing via dp[i] != dp[i-1].

    O(n * budget * risk_limit) time and space.

    Negative budgets/limits used to sail straight into `range(budget + 1)`,
    which is empty, so `dp[n][budget][risk_limit]` then indexed backwards
    into the table and returned a confidently wrong number instead of
    failing. Negative costs would break the 0/1 invariant the same way.
    """
    if budget < 0 or risk_limit < 0:
        raise ValueError(
            f"budget and risk_limit must be non-negative, "
            f"got budget={budget}, risk_limit={risk_limit}"
        )
    for s in stocks:
        if s.cost < 0 or s.risk < 0:
            raise ValueError(
                f"{s.symbol}: cost and risk must be non-negative, "
                f"got cost={s.cost}, risk={s.risk}"
            )

    n = len(stocks)
    dp = [[[0.0] * (risk_limit + 1) for _ in range(budget + 1)] for _ in range(n + 1)]
    take = [[[False] * (risk_limit + 1) for _ in range(budget + 1)] for _ in range(n + 1)]

    for i in range(1, n + 1):
        s = stocks[i - 1]
        for b in range(budget + 1):
            for r in range(risk_limit + 1):
                best = dp[i - 1][b][r]
                took = False
                if s.cost <= b and s.risk <= r:
                    candidate = dp[i - 1][b - s.cost][r - s.risk] + s.expected_return
                    if candidate > best:
                        best = candidate
                        took = True
                dp[i][b][r] = best
                take[i][b][r] = took

    selected: List[str] = []
    b, r = budget, risk_limit
    for i in range(n, 0, -1):
        if take[i][b][r]:
            s = stocks[i - 1]
            selected.append(s.symbol)
            b -= s.cost
            r -= s.risk
    selected.reverse()

    return dp[n][budget][risk_limit], selected
