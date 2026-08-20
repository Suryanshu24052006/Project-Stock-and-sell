from app.dsa.monotonic_stack import days_until_higher, stock_span


def naive_span(prices):
    out = []
    for i, p in enumerate(prices):
        count = 1
        j = i - 1
        while j >= 0 and prices[j] <= p:
            count += 1
            j -= 1
        out.append(count)
    return out


def naive_days_until_higher(prices):
    out = []
    for i, p in enumerate(prices):
        nxt = 0
        for j in range(i + 1, len(prices)):
            if prices[j] > p:
                nxt = j - i
                break
        out.append(nxt)
    return out


def test_span_textbook_case():
    assert stock_span([100, 80, 60, 70, 60, 75, 85]) == [1, 1, 1, 2, 1, 4, 6]


def test_span_monotonic_increasing():
    assert stock_span([1, 2, 3, 4]) == [1, 2, 3, 4]


def test_span_monotonic_decreasing():
    assert stock_span([4, 3, 2, 1]) == [1, 1, 1, 1]


def test_span_flat_tape_counts_equal_prices():
    assert stock_span([5, 5, 5]) == [1, 2, 3]


def test_span_empty_and_single():
    assert stock_span([]) == []
    assert stock_span([42.0]) == [1]


def test_days_until_higher_basic():
    assert days_until_higher([10, 12, 11, 15]) == [1, 2, 1, 0]


def test_days_until_higher_never_recovers():
    assert days_until_higher([9, 8, 7]) == [0, 0, 0]


def test_days_until_higher_flat_needs_strictly_greater():
    assert days_until_higher([5, 5, 5]) == [0, 0, 0]


def test_days_until_higher_empty():
    assert days_until_higher([]) == []


def test_matches_naive_on_random_tapes():
    import random

    rng = random.Random(4)
    for _ in range(200):
        prices = [float(rng.randint(1, 20)) for _ in range(rng.randint(0, 25))]
        assert stock_span(prices) == naive_span(prices)
        assert days_until_higher(prices) == naive_days_until_higher(prices)


def test_span_is_linear_not_quadratic():
    """Amortised O(n): a strictly decreasing tape is the worst case for
    pushes and a strictly increasing one for pops; both must finish fast."""
    big = list(range(50_000, 0, -1))
    assert len(stock_span(big)) == 50_000
    assert len(days_until_higher(list(range(50_000)))) == 50_000
