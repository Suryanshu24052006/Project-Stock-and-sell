"""
Monotonic stack, applied to price-tape technical analysis.

Two classic O(n) monotonic-stack walks, framed as the two readouts the
dashboard overlays on the price chart:

  stock_span(prices)         -- "how many consecutive days up to and
                                including today has the price been
                                <= today's price?"  The textbook stock
                                span problem.
  days_until_higher(prices)  -- "how many days until the price first
                                exceeds today's?"  A next-greater-element
                                walk, read as resistance-break detection.

Both are O(n) time and O(n) space: every index is pushed and popped at
most once, so the inner while loop is amortised O(1) despite looking
quadratic.
"""
from typing import List


def stock_span(prices: List[float]) -> List[int]:
    """
    span[i] = number of consecutive days ending at i (inclusive) whose
    price is <= prices[i]. span[i] >= 1 always, since day i counts itself.

    The stack holds indices of days whose price is strictly greater than
    every day after them -- i.e. the days that can still "block" a future
    span. O(n) time, O(n) space.
    """
    span: List[int] = []
    stack: List[int] = []  # indices, prices strictly decreasing

    for i, price in enumerate(prices):
        # Days whose price is <= today's cannot block today's span; the
        # span they already computed is absorbed into today's.
        while stack and prices[stack[-1]] <= price:
            stack.pop()
        span.append(i + 1 if not stack else i - stack[-1])
        stack.append(i)

    return span


def days_until_higher(prices: List[float]) -> List[int]:
    """
    result[i] = number of days you must wait after day i for a price
    strictly greater than prices[i], or 0 if no such day exists in the
    tape (i.e. the price never breaks that level again).

    Next-greater-element walk with a decreasing stack of unresolved
    indices. O(n) time, O(n) space.
    """
    n = len(prices)
    result = [0] * n
    stack: List[int] = []  # indices still waiting for a higher price

    for i, price in enumerate(prices):
        while stack and prices[stack[-1]] < price:
            j = stack.pop()
            result[j] = i - j
        stack.append(i)

    # Indices left on the stack never saw a higher price; they stay 0.
    return result
