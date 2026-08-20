import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import portfolio, watchlist

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_state():
    portfolio.reset_nav()
    watchlist.reset_watchlist()
    yield


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_list_tickers():
    tickers = client.get("/stocks").json()["tickers"]
    assert "AAPL" in tickers and len(tickers) >= 2


def test_prices_span_and_resistance_line_up():
    prices = client.get("/stocks/AAPL/prices").json()["prices"]
    span = client.get("/stocks/AAPL/span").json()["span"]
    resistance = client.get("/stocks/AAPL/resistance").json()["days_until_higher"]
    assert len(prices) == len(span) == len(resistance)
    assert all(s >= 1 for s in span)


def test_unknown_ticker_is_404_not_500():
    assert client.get("/stocks/NOTREAL/prices").status_code == 404
    assert client.get("/stocks/NOTREAL/span").status_code == 404


def test_movers_route_is_not_swallowed_by_the_symbol_route():
    """/stocks/movers/top must not be parsed as ticker 'movers'."""
    body = client.get("/stocks/movers/top?k=3").json()
    assert len(body["gainers"]) == 3 and len(body["losers"]) == 3
    assert body["gainers"][0][1] >= body["gainers"][-1][1]
    assert body["losers"][0][1] <= body["losers"][-1][1]


def test_movers_rejects_bad_k():
    assert client.get("/stocks/movers/top?k=0").status_code == 422


@pytest.mark.parametrize("strategy", ["single", "unlimited", "cooldown"])
def test_optimal_trades_strategies(strategy):
    body = client.post(
        "/analytics/optimal-trades", json={"symbol": "AAPL", "strategy": strategy}
    ).json()
    assert body["max_profit"] >= 0


def test_fee_strategy_requires_a_fee():
    assert client.post(
        "/analytics/optimal-trades", json={"symbol": "AAPL", "strategy": "fee"}
    ).status_code == 422
    assert client.post(
        "/analytics/optimal-trades",
        json={"symbol": "AAPL", "strategy": "fee", "fee": 1.0},
    ).status_code == 200


def test_k_strategy_requires_k():
    assert client.post(
        "/analytics/optimal-trades", json={"symbol": "AAPL", "strategy": "k_transactions"}
    ).status_code == 422


def test_profit_only_strategies_explain_the_empty_trade_list():
    body = client.post(
        "/analytics/optimal-trades", json={"symbol": "AAPL", "strategy": "cooldown"}
    ).json()
    assert body["trades"] == [] and body["note"]


def test_unlimited_returns_usable_trade_indices():
    body = client.post(
        "/analytics/optimal-trades", json={"symbol": "AAPL", "strategy": "unlimited"}
    ).json()
    prices = client.get("/stocks/AAPL/prices").json()["prices"]
    for buy, sell in body["trades"]:
        assert 0 <= buy < sell < len(prices)


def test_optimize_respects_the_caps():
    body = client.post(
        "/portfolio/optimize",
        json={
            "stocks": [
                {"symbol": "AAPL", "cost": 4, "risk": 3, "expected_return": 6},
                {"symbol": "KO", "cost": 2, "risk": 1, "expected_return": 2.5},
            ],
            "budget": 5,
            "risk_limit": 4,
        },
    ).json()
    assert body["budget_used"] <= 5 and body["risk_used"] <= 4


def test_optimize_rejects_over_cap_budget():
    resp = client.post(
        "/portfolio/optimize",
        json={
            "stocks": [{"symbol": "A", "cost": 1, "risk": 1, "expected_return": 1}],
            "budget": 5000,
            "risk_limit": 5,
        },
    )
    assert resp.status_code == 422


def test_optimize_rejects_duplicate_symbols():
    resp = client.post(
        "/portfolio/optimize",
        json={
            "stocks": [
                {"symbol": "A", "cost": 1, "risk": 1, "expected_return": 1},
                {"symbol": "a", "cost": 2, "risk": 1, "expected_return": 3},
            ],
            "budget": 5,
            "risk_limit": 5,
        },
    )
    assert resp.status_code == 422


def test_nav_update_then_range():
    for day, delta in [(0, 500), (2, -120), (4, 300)]:
        client.post("/portfolio/nav/update", json={"day": day, "delta": delta})
    assert client.get("/portfolio/nav/range?start_day=0&end_day=4").json()["net_change"] == 680
    assert client.get("/portfolio/nav/range?start_day=1&end_day=3").json()["net_change"] == -120


def test_nav_reversed_range_is_422_not_a_wrong_number():
    resp = client.get("/portfolio/nav/range?start_day=4&end_day=1")
    assert resp.status_code == 422


def test_nav_day_out_of_range_is_422_not_a_silent_drop():
    assert client.post("/portfolio/nav/update", json={"day": 99999, "delta": 1}).status_code == 422
    assert client.post("/portfolio/nav/update", json={"day": -1, "delta": 1}).status_code == 422


def test_nav_reset_clears_the_ledger():
    client.post("/portfolio/nav/update", json={"day": 3, "delta": 250})
    client.post("/portfolio/nav/reset")
    assert client.get("/portfolio/nav/range?start_day=0&end_day=10").json()["net_change"] == 0


def test_diversify_returns_a_spanning_tree():
    body = client.post(
        "/analytics/diversify", json={"symbols": ["AAPL", "GOOG", "TSLA", "KO"]}
    ).json()
    assert len(body["tree_edges"]) == 3
    assert all(0.0 <= e["correlation"] <= 1.0 for e in body["tree_edges"])
    assert "heuristic" in body["note"].lower()


def test_diversify_needs_at_least_two_symbols():
    assert client.post("/analytics/diversify", json={"symbols": ["AAPL"]}).status_code == 422


def test_diversify_rejects_duplicates():
    assert client.post(
        "/analytics/diversify", json={"symbols": ["AAPL", "AAPL"]}
    ).status_code == 422


def test_diversify_unknown_symbol_is_404():
    assert client.post(
        "/analytics/diversify", json={"symbols": ["AAPL", "NOTREAL"]}
    ).status_code == 404


def test_watchlist_evicts_least_recently_viewed():
    tickers = client.get("/stocks").json()["tickers"][:6]
    for t in tickers:
        body = client.post(f"/watchlist/view/{t}").json()
    assert body["recently_viewed"][0] == tickers[-1]
    assert len(body["recently_viewed"]) == body["capacity"]
    assert tickers[0] not in body["recently_viewed"]


def test_watchlist_get_does_not_reorder():
    client.post("/watchlist/view/AAPL")
    client.post("/watchlist/view/GOOG")
    assert client.get("/watchlist").json()["recently_viewed"] == ["GOOG", "AAPL"]
    assert client.get("/watchlist").json()["recently_viewed"] == ["GOOG", "AAPL"]


def test_watchlist_unknown_ticker_is_404():
    assert client.post("/watchlist/view/NOTREAL").status_code == 404


def test_frontend_is_served_and_root_redirects():
    assert client.get("/", follow_redirects=False).status_code in (307, 308)
    page = client.get("/app/")
    assert page.status_code == 200 and "PortLedger" in page.text
