import random

import pytest

from app.dsa.lru_cache import MISSING, LRUCache


def test_put_and_get():
    c = LRUCache(2)
    c.put("AAPL", 1)
    c.put("GOOG", 2)
    assert c.get("AAPL") == 1
    assert c.keys_in_order() == ["AAPL", "GOOG"]


def test_eviction_drops_least_recently_used():
    c = LRUCache(2)
    c.put("A", 1)
    c.put("B", 2)
    c.get("A")          # A is now most recent, B is the eviction target
    c.put("C", 3)
    assert c.keys_in_order() == ["C", "A"]
    assert c.get("B") is None


def test_put_existing_key_updates_and_promotes():
    c = LRUCache(3)
    c.put("A", 1)
    c.put("B", 2)
    c.put("A", 99)
    assert c.get("A") == 99
    assert c.keys_in_order() == ["A", "B"]
    assert len(c) == 2


def test_miss_returns_none():
    assert LRUCache(2).get("NOPE") is None


# --- regression guards ---

@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_non_positive_capacity_rejected(capacity):
    """LRUCache(0).put(...) used to raise AttributeError: the eviction
    branch fired immediately and unlinked the head sentinel, whose .prev
    is None, corrupting the list."""
    with pytest.raises(ValueError):
        LRUCache(capacity)


def test_stored_none_is_distinguishable_from_a_miss():
    c = LRUCache(2)
    c.put("A", None)
    assert c.get("A") is None
    assert c.get("A", MISSING) is None      # present, value is None
    assert c.get("ZZZ", MISSING) is MISSING  # genuinely absent


def test_contains_does_not_reorder():
    c = LRUCache(3)
    c.put("A", 1)
    c.put("B", 2)
    assert "A" in c
    assert c.keys_in_order() == ["B", "A"]  # membership test is not a view


def test_matches_naive_lru_under_random_traffic():
    rng = random.Random(11)
    for _ in range(200):
        cap = rng.randint(1, 5)
        c = LRUCache(cap)
        ref = []
        for _ in range(60):
            key = rng.randrange(8)
            if rng.random() < 0.5:
                c.put(key, key * 10)
                if key in ref:
                    ref.remove(key)
                ref.insert(0, key)
                if len(ref) > cap:
                    ref.pop()
            else:
                c.get(key)
                if key in ref:
                    ref.remove(key)
                    ref.insert(0, key)
            assert c.keys_in_order() == ref
