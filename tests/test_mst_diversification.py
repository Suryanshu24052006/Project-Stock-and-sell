import random

import pytest

from app.dsa.mst_diversification import (
    build_diversification_tree,
    compute_correlation_matrix,
    daily_returns,
    pearson_correlation,
)


def test_daily_returns():
    assert daily_returns([100.0, 110.0, 99.0]) == pytest.approx([0.1, -0.1])


def test_daily_returns_needs_two_points():
    assert daily_returns([5.0]) == []
    assert daily_returns([]) == []


def test_perfect_positive_and_negative_correlation():
    assert pearson_correlation([1, 2, 3, 4], [2, 4, 6, 8]) == pytest.approx(1.0)
    assert pearson_correlation([1, 2, 3, 4], [8, 6, 4, 2]) == pytest.approx(-1.0)


def test_flat_series_has_no_correlation():
    assert pearson_correlation([1, 1, 1], [1, 2, 3]) == 0.0


def test_correlation_stays_in_domain():
    """Floating-point error used to push a perfect correlation slightly
    past 1.0, which reads as an out-of-domain coefficient downstream."""
    for _ in range(200):
        rng = random.Random()
        a = [rng.uniform(-1, 1) for _ in range(30)]
        b = [x * 3.7 + 0.5 for x in a]
        assert -1.0 <= pearson_correlation(a, b) <= 1.0


def test_correlation_matrix_covers_every_pair_once():
    corr = compute_correlation_matrix({"A": [1, 2, 3], "B": [3, 2, 1], "C": [1, 3, 2]})
    assert set(corr) == {("A", "B"), ("A", "C"), ("B", "C")}


def test_tree_has_n_minus_one_edges():
    symbols = ["A", "B", "C", "D"]
    corr = {
        ("A", "B"): 0.9, ("A", "C"): 0.1, ("A", "D"): 0.5,
        ("B", "C"): 0.4, ("B", "D"): 0.2, ("C", "D"): 0.8,
    }
    edges = build_diversification_tree(symbols, corr)
    assert len(edges) == 3
    assert {s for a, b, _ in edges for s in (a, b)} == set(symbols)


def test_tree_is_minimal_by_total_absolute_correlation():
    """Cross-check Prim's against Kruskal's on random complete graphs."""
    def kruskal_total(symbols, corr):
        parent = {s: s for s in symbols}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        total = 0.0
        for w, a, b in sorted((abs(w), a, b) for (a, b), w in corr.items()):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
                total += w
        return total

    rng = random.Random(17)
    for _ in range(150):
        n = rng.randint(2, 7)
        symbols = [f"S{i}" for i in range(n)]
        corr = {
            (symbols[i], symbols[j]): round(rng.uniform(-1, 1), 4)
            for i in range(n)
            for j in range(i + 1, n)
        }
        edges = build_diversification_tree(symbols, corr)
        assert len(edges) == n - 1
        assert sum(w for _, _, w in edges) == pytest.approx(kruskal_total(symbols, corr))


def test_fewer_than_two_symbols_has_no_edges():
    assert build_diversification_tree([], {}) == []
    assert build_diversification_tree(["A"], {}) == []


# --- regression guards ---

def test_zero_price_rejected_with_a_useful_message():
    with pytest.raises(ValueError, match="strictly positive"):
        daily_returns([100.0, 0.0, 50.0])


def test_mismatched_series_lengths_rejected():
    """The shorter series used to be indexed off the end (IndexError) or
    silently truncated, depending on which argument was shorter."""
    with pytest.raises(ValueError):
        pearson_correlation([1.0, 2.0, 3.0], [1.0, 2.0])


def test_too_few_observations_rejected():
    with pytest.raises(ValueError):
        pearson_correlation([], [])
    with pytest.raises(ValueError):
        pearson_correlation([1.0], [2.0])


def test_missing_correlation_pair_raises_instead_of_defaulting_to_zero():
    """An absent pair used to default to weight 0.0 -- the *most*
    attractive weight in a minimum spanning tree -- so an incomplete
    matrix built a tree entirely out of pairs it knew nothing about."""
    with pytest.raises(KeyError):
        build_diversification_tree(["A", "B", "C"], {("A", "B"): 0.9})


def test_duplicate_symbols_rejected_instead_of_making_a_self_loop():
    with pytest.raises(ValueError, match="duplicate"):
        build_diversification_tree(["A", "A", "B"], {("A", "B"): 0.5})


def test_tie_breaking_is_deterministic():
    """`visited` was a set, so equal-weight ties resolved by hash order
    and the same input could produce different trees run to run."""
    symbols = ["A", "B", "C", "D"]
    corr = {
        ("A", "B"): 0.5, ("A", "C"): 0.5, ("A", "D"): 0.5,
        ("B", "C"): 0.5, ("B", "D"): 0.5, ("C", "D"): 0.5,
    }
    first = build_diversification_tree(symbols, corr)
    for _ in range(20):
        assert build_diversification_tree(symbols, corr) == first
