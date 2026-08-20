import random

import pytest

from app.dsa.fenwick_tree import FenwickTree


def test_point_update_and_prefix_sum():
    ft = FenwickTree(10)
    ft.update(0, 5)
    ft.update(3, 2)
    ft.update(5, -1)
    assert ft.prefix_sum(0) == 5
    assert ft.prefix_sum(3) == 7
    assert ft.prefix_sum(5) == 6
    assert ft.prefix_sum(9) == 6


def test_range_sum():
    ft = FenwickTree(10)
    for i, v in enumerate([1, 2, 3, 4, 5]):
        ft.update(i, v)
    assert ft.range_sum(0, 4) == 15
    assert ft.range_sum(1, 3) == 9
    assert ft.range_sum(2, 2) == 3


def test_repeated_updates_accumulate():
    ft = FenwickTree(5)
    ft.update(2, 10)
    ft.update(2, -4)
    assert ft.prefix_sum(2) == 6
    assert ft.range_sum(2, 2) == 6


def test_empty_prefix_is_zero():
    assert FenwickTree(5).prefix_sum(-1) == 0.0


def test_total():
    ft = FenwickTree(6)
    for i, v in enumerate([1.5, -2.0, 3.25]):
        ft.update(i, v)
    assert ft.total() == pytest.approx(2.75)


# --- regression guards for bugs found in the first pass ---

def test_negative_index_raises_instead_of_hanging():
    """update(-1) used to loop forever: i & (-i) is 0 for i <= 0, so the
    tree walk parked on index 0 and `while i <= self.n` never ended."""
    ft = FenwickTree(5)
    with pytest.raises(IndexError):
        ft.update(-1, 1.0)
    with pytest.raises(IndexError):
        ft.update(-99, 1.0)


def test_out_of_range_update_raises_instead_of_silently_dropping():
    ft = FenwickTree(5)
    with pytest.raises(IndexError):
        ft.update(5, 100.0)
    assert ft.total() == 0.0


def test_out_of_range_prefix_sum_raises_cleanly():
    ft = FenwickTree(5)
    with pytest.raises(IndexError):
        ft.prefix_sum(5)
    with pytest.raises(IndexError):
        ft.prefix_sum(-2)


def test_reversed_range_raises_instead_of_returning_garbage():
    ft = FenwickTree(5)
    ft.update(1, 10)
    with pytest.raises(ValueError):
        ft.range_sum(3, 1)


def test_negative_size_rejected():
    with pytest.raises(ValueError):
        FenwickTree(-1)


def test_matches_naive_prefix_sums_under_random_updates():
    rng = random.Random(99)
    n = 40
    ft = FenwickTree(n)
    naive = [0.0] * n
    for _ in range(300):
        i = rng.randrange(n)
        d = rng.uniform(-50, 50)
        ft.update(i, d)
        naive[i] += d
    for _ in range(100):
        left = rng.randrange(n)
        right = rng.randrange(left, n)
        assert ft.range_sum(left, right) == pytest.approx(sum(naive[left : right + 1]))
