import random

from app.dsa.heap_utils import top_gainers, top_losers

SAMPLE = {"AAPL": 2.4, "GOOG": -1.1, "TSLA": 5.9, "KO": 0.3, "NVDA": -3.2}


def test_top_gainers_orders_largest_first():
    assert top_gainers(SAMPLE, 3) == [("TSLA", 5.9), ("AAPL", 2.4), ("KO", 0.3)]


def test_top_losers_orders_smallest_first():
    assert top_losers(SAMPLE, 3) == [("NVDA", -3.2), ("GOOG", -1.1), ("KO", 0.3)]


def test_k_larger_than_input_returns_everything():
    assert len(top_gainers(SAMPLE, 99)) == len(SAMPLE)


def test_empty_input():
    assert top_gainers({}, 3) == []
    assert top_losers({}, 3) == []


# --- regression guard ---

def test_non_positive_k_returns_empty_instead_of_raising():
    """k == 0 used to raise IndexError: the `len(heap) < k` branch never
    fired, so the first symbol read heap[0] on an empty heap."""
    assert top_gainers(SAMPLE, 0) == []
    assert top_gainers(SAMPLE, -5) == []
    assert top_losers(SAMPLE, 0) == []


def test_matches_a_full_sort():
    rng = random.Random(3)
    for _ in range(300):
        data = {f"S{i}": round(rng.uniform(-9, 9), 3) for i in range(rng.randint(1, 15))}
        k = rng.randint(1, 18)
        assert [v for _, v in top_gainers(data, k)] == [
            v for _, v in sorted(data.items(), key=lambda x: -x[1])[:k]
        ]
        assert [v for _, v in top_losers(data, k)] == [
            v for _, v in sorted(data.items(), key=lambda x: x[1])[:k]
        ]
