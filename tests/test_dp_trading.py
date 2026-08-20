import functools
import random

import pytest

from app.dsa.dp_trading import (
    max_profit_cooldown,
    max_profit_fee,
    max_profit_k_transactions,
    max_profit_single,
    max_profit_unlimited,
    max_profit_unlimited_with_trades,
)

TAPE = [7.0, 1.0, 5.0, 3.0, 6.0, 4.0]


# --- reference implementations, deliberately slow and obviously correct ---

def ref_k(prices, k):
    n = len(prices)

    @functools.lru_cache(None)
    def f(i, t, holding):
        if i == n:
            return 0.0
        best = f(i + 1, t, holding)
        if holding:
            best = max(best, prices[i] + f(i + 1, t, False))
        elif t > 0:
            best = max(best, -prices[i] + f(i + 1, t - 1, True))
        return best

    out = f(0, k, False)
    f.cache_clear()
    return out


def ref_cooldown(prices):
    n = len(prices)

    @functools.lru_cache(None)
    def f(i, holding, cooling):
        if i >= n:
            return 0.0
        best = f(i + 1, holding, False)
        if holding:
            best = max(best, prices[i] + f(i + 1, False, True))
        elif not cooling:
            best = max(best, -prices[i] + f(i + 1, True, False))
        return best

    out = f(0, False, False)
    f.cache_clear()
    return out


def ref_fee(prices, fee):
    n = len(prices)

    @functools.lru_cache(None)
    def f(i, holding):
        if i >= n:
            return 0.0
        best = f(i + 1, holding)
        if holding:
            best = max(best, prices[i] - fee + f(i + 1, False))
        else:
            best = max(best, -prices[i] + f(i + 1, True))
        return best

    out = f(0, False)
    f.cache_clear()
    return out


# --- single transaction ---

def test_single_finds_best_pair():
    profit, trade = max_profit_single(TAPE)
    assert profit == pytest.approx(5.0)
    assert trade == (1, 4)


def test_single_no_profit_returns_none_trade():
    assert max_profit_single([9.0, 8.0, 7.0]) == (0.0, None)


def test_single_empty_and_singleton():
    assert max_profit_single([]) == (0.0, None)
    assert max_profit_single([5.0]) == (0.0, None)


# --- unlimited ---

def test_unlimited_sums_every_upswing():
    assert max_profit_unlimited(TAPE) == pytest.approx(7.0)


def test_unlimited_with_trades_reports_consistent_trades():
    profit, trades = max_profit_unlimited_with_trades(TAPE)
    assert profit == pytest.approx(max_profit_unlimited(TAPE))
    assert sum(TAPE[sell] - TAPE[buy] for buy, sell in trades) == pytest.approx(profit)
    assert all(buy < sell for buy, sell in trades)


def test_unlimited_terminates_on_flat_tape():
    profit, trades = max_profit_unlimited_with_trades([3.0] * 50)
    assert profit == 0.0
    assert trades == []


# --- cooldown / fee / k ---

def test_cooldown_matches_reference():
    assert max_profit_cooldown([1.0, 2.0, 3.0, 0.0, 2.0]) == pytest.approx(3.0)


def test_fee_charges_per_round_trip():
    assert max_profit_fee([1.0, 3.0, 2.0, 8.0, 4.0, 9.0], 2.0) == pytest.approx(8.0)


def test_k_transactions_caps_the_count():
    assert max_profit_k_transactions([3.0, 2.0, 6.0, 5.0, 0.0, 3.0], 2) == pytest.approx(7.0)


def test_k_zero_is_zero():
    assert max_profit_k_transactions(TAPE, 0) == 0.0


def test_empty_tapes():
    assert max_profit_cooldown([]) == 0.0
    assert max_profit_fee([], 1.0) == 0.0
    assert max_profit_k_transactions([], 5) == 0.0
    assert max_profit_unlimited([]) == 0.0


# --- regression guards ---

def test_negative_fee_rejected():
    with pytest.raises(ValueError):
        max_profit_fee(TAPE, -1.0)


def test_negative_k_rejected():
    with pytest.raises(ValueError):
        max_profit_k_transactions(TAPE, -1)


# --- randomized cross-checks against the slow references ---

@pytest.mark.parametrize("seed", [1, 2, 3])
def test_all_strategies_match_reference(seed):
    rng = random.Random(seed)
    for _ in range(120):
        prices = [float(rng.randint(1, 14)) for _ in range(rng.randint(0, 9))]
        k = rng.randint(0, 4)
        fee = float(rng.randint(0, 4))
        assert max_profit_k_transactions(prices, k) == pytest.approx(ref_k(prices, k))
        assert max_profit_cooldown(prices) == pytest.approx(ref_cooldown(prices))
        assert max_profit_fee(prices, fee) == pytest.approx(ref_fee(prices, fee))
        profit, trades = max_profit_unlimited_with_trades(prices)
        assert profit == pytest.approx(max_profit_unlimited(prices))
        assert sum(prices[s] - prices[b] for b, s in trades) == pytest.approx(profit)
