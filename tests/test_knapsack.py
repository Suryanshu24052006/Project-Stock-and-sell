import random
from itertools import combinations

import pytest

from app.dsa.knapsack import StockOption, optimize_portfolio

CANDIDATES = [
    StockOption("AAPL", 4, 3, 6.0),
    StockOption("GOOG", 3, 2, 4.0),
    StockOption("TSLA", 5, 6, 8.0),
    StockOption("KO", 2, 1, 2.5),
]


def brute_force(stocks, budget, risk_limit):
    best = 0.0
    for r in range(len(stocks) + 1):
        for combo in combinations(stocks, r):
            if sum(s.cost for s in combo) <= budget and sum(s.risk for s in combo) <= risk_limit:
                best = max(best, sum(s.expected_return for s in combo))
    return best


def test_respects_both_constraints():
    total, selected = optimize_portfolio(CANDIDATES, budget=7, risk_limit=5)
    by_symbol = {s.symbol: s for s in CANDIDATES}
    assert sum(by_symbol[s].cost for s in selected) <= 7
    assert sum(by_symbol[s].risk for s in selected) <= 5
    assert total == pytest.approx(sum(by_symbol[s].expected_return for s in selected))


def test_matches_brute_force_on_the_sample():
    total, _ = optimize_portfolio(CANDIDATES, budget=7, risk_limit=5)
    assert total == pytest.approx(brute_force(CANDIDATES, 7, 5))


def test_zero_budget_selects_nothing():
    total, selected = optimize_portfolio(CANDIDATES, budget=0, risk_limit=0)
    assert total == 0.0
    assert selected == []


def test_empty_candidate_list():
    assert optimize_portfolio([], budget=10, risk_limit=10) == (0.0, [])


def test_each_stock_used_at_most_once():
    total, selected = optimize_portfolio(CANDIDATES, budget=200, risk_limit=100)
    assert len(selected) == len(set(selected))
    assert total == pytest.approx(sum(s.expected_return for s in CANDIDATES))


def test_negative_return_candidates_are_skipped():
    stocks = [StockOption("BAD", 1, 1, -5.0), StockOption("GOOD", 1, 1, 3.0)]
    total, selected = optimize_portfolio(stocks, budget=10, risk_limit=10)
    assert selected == ["GOOD"]
    assert total == pytest.approx(3.0)


# --- regression guards ---

def test_negative_budget_or_risk_limit_rejected():
    """A negative cap used to make range(budget + 1) empty, after which
    dp[n][budget][risk_limit] indexed backwards and returned a wrong
    number rather than failing."""
    with pytest.raises(ValueError):
        optimize_portfolio(CANDIDATES, budget=-1, risk_limit=5)
    with pytest.raises(ValueError):
        optimize_portfolio(CANDIDATES, budget=5, risk_limit=-1)


def test_negative_cost_or_risk_rejected():
    with pytest.raises(ValueError):
        optimize_portfolio([StockOption("X", -1, 1, 1.0)], budget=5, risk_limit=5)


def test_matches_brute_force_on_random_instances():
    rng = random.Random(21)
    for _ in range(150):
        n = rng.randint(0, 7)
        stocks = [
            StockOption(f"S{i}", rng.randint(0, 4), rng.randint(0, 3), round(rng.uniform(-2, 6), 2))
            for i in range(n)
        ]
        budget, risk_limit = rng.randint(0, 9), rng.randint(0, 7)
        total, selected = optimize_portfolio(stocks, budget, risk_limit)
        assert total == pytest.approx(brute_force(stocks, budget, risk_limit))

        # the reconstructed selection must actually add up to the reported total
        by_symbol = {s.symbol: s for s in stocks}
        assert sum(by_symbol[s].expected_return for s in selected) == pytest.approx(total)
        assert sum(by_symbol[s].cost for s in selected) <= budget
        assert sum(by_symbol[s].risk for s in selected) <= risk_limit
