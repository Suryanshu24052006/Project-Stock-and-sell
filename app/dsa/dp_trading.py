"""
Dynamic-programming trade-execution engine.

Each function is a well-known "Best Time to Buy and Sell Stock" variant,
repurposed as a selectable strategy in an optimal-trade simulator. The
LeetCode numbers are noted purely as a reference for anyone checking the
DP recurrence against a known source.
"""
from typing import List, Optional, Tuple


def max_profit_single(prices: List[float]) -> Tuple[float, Optional[Tuple[int, int]]]:
    """
    At most one transaction (LC 121). Track the running minimum and the
    best profit seen so far. O(n) time, O(1) space.
    Returns (profit, (buy_day, sell_day)) or (0.0, None) if no profit exists.
    """
    if not prices:
        return 0.0, None

    min_price, min_idx = prices[0], 0
    best_profit = 0.0
    best_buy = best_sell = -1

    for i in range(1, len(prices)):
        profit = prices[i] - min_price
        if profit > best_profit:
            best_profit = profit
            best_buy, best_sell = min_idx, i
        if prices[i] < min_price:
            min_price, min_idx = prices[i], i

    trade = (best_buy, best_sell) if best_buy != -1 else None
    return best_profit, trade


def max_profit_unlimited_with_trades(prices: List[float]) -> Tuple[float, List[Tuple[int, int]]]:
    """
    Unlimited transactions (LC 122). Every local valley-to-peak run is a
    trade worth taking -- greedy is optimal here because capturing each
    upswing separately never loses to capturing a longer combined swing.
    O(n) time, O(n) space for the trade list.
    """
    n = len(prices)
    trades: List[Tuple[int, int]] = []
    profit = 0.0
    i = 0

    while i < n - 1:
        while i < n - 1 and prices[i + 1] <= prices[i]:
            i += 1
        buy = i
        while i < n - 1 and prices[i + 1] >= prices[i]:
            i += 1
        sell = i
        if sell > buy:
            profit += prices[sell] - prices[buy]
            trades.append((buy, sell))

    return profit, trades


def max_profit_unlimited(prices: List[float]) -> float:
    """Sum of positive adjacent differences -- equivalent total to the
    valley/peak walk above, used as the unconstrained fallback for the
    'at most k transactions' strategy once k stops being a real limit."""
    return sum(max(prices[i + 1] - prices[i], 0.0) for i in range(len(prices) - 1))


def max_profit_cooldown(prices: List[float]) -> float:
    """
    Unlimited transactions with a mandatory 1-day cooldown after selling
    (LC 309). Three-state DP carried day to day:
      hold -- currently holding a share
      sold -- just sold today (must rest tomorrow)
      rest -- holding nothing, free to buy
    O(n) time, O(1) space.
    """
    if not prices:
        return 0.0

    hold = -prices[0]
    sold = 0.0
    rest = 0.0

    for i in range(1, len(prices)):
        prev_hold, prev_sold, prev_rest = hold, sold, rest
        hold = max(prev_hold, prev_rest - prices[i])
        sold = prev_hold + prices[i]
        rest = max(prev_rest, prev_sold)

    return max(sold, rest)


def max_profit_fee(prices: List[float], fee: float) -> float:
    """
    Unlimited transactions, flat fee charged per completed round trip
    (LC 714). Two-state cash/hold DP. O(n) time, O(1) space.
    """
    if fee < 0:
        raise ValueError(f"fee must be non-negative, got {fee}")
    if not prices:
        return 0.0

    cash, hold = 0.0, -prices[0]
    for i in range(1, len(prices)):
        cash = max(cash, hold + prices[i] - fee)
        hold = max(hold, cash - prices[i])

    return cash


def max_profit_k_transactions(prices: List[float], k: int) -> float:
    """
    At most k transactions (LC 188). Once k >= n // 2, the constraint
    can no longer bind, so it degrades to the unlimited case to avoid
    needless O(nk) work. Otherwise, O(n*k) DP over per-k cash/hold pairs.
    """
    if k < 0:
        raise ValueError(f"k must be non-negative, got {k}")
    n = len(prices)
    if n == 0 or k == 0:
        return 0.0
    if k >= n // 2:
        return max_profit_unlimited(prices)

    hold = [-prices[0]] * (k + 1)
    cash = [0.0] * (k + 1)

    for i in range(1, n):
        for t in range(1, k + 1):
            cash[t] = max(cash[t], hold[t] + prices[i])
            hold[t] = max(hold[t], cash[t - 1] - prices[i])

    return cash[k]
