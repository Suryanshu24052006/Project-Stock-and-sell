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
