# PortLedger

**A stock & portfolio management engine where every feature is a data structure doing its actual job — not a toy problem bolted onto a CRUD app.**

![CI](https://github.com/Suryanshu24052006/Project-Stock-and-sell/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

## What this is

PortLedger is a small but complete stock/portfolio management system — price history, technical analysis, trade simulation, portfolio allocation, NAV tracking, diversification analysis, a watchlist, and a leaderboard. Every one of those seven features is backed by a specific, deliberately-chosen data structure or algorithm, picked because it's the right tool for that job, not retrofitted after the fact.

The point isn't "here's a trading app." It's "here's someone who reaches for a Fenwick tree instead of re-summing an array, and a hand-rolled LRU cache instead of `OrderedDict`, because they understand *why* those are faster."

## DSA → feature map

| # | Feature | Structure / Algorithm | Complexity | Where |
|---|---------|------------------------|------------|-------|
| 01 | Stock span & resistance-break detection | Monotonic stack | O(n) | `app/dsa/monotonic_stack.py` |
| 02 | Optimal trade simulator (5 constraint variants) | Dynamic programming | O(n) – O(n·k) | `app/dsa/dp_trading.py` |
| 03 | Budget + risk-constrained portfolio allocation | 0/1 knapsack (2 constraints) | O(n·budget·risk) | `app/dsa/knapsack.py` |
| 04 | NAV ledger range queries | Fenwick tree (BIT) | O(log n) | `app/dsa/fenwick_tree.py` |
| 05 | Diversification recommender | Correlation graph + Prim's MST | O(V²) | `app/dsa/mst_diversification.py` |
| 06 | Watchlist cache (recently viewed) | LRU cache (hashmap + doubly linked list, hand-built) | O(1) | `app/dsa/lru_cache.py` |
| 07 | Top gainers/losers leaderboard | Bounded min-heap | O(n log k) | `app/dsa/heap_utils.py` |

The trade simulator alone covers five LeetCode "Best Time to Buy and Sell Stock" variants (single transaction, unlimited, cooldown, transaction fee, at-most-k) as five selectable strategies against the same price tape — each one a distinct DP recurrence, not a parameter tweak on one formula.

## Tech stack

- **Backend:** Python + FastAPI, Pydantic v2 models, auto-generated OpenAPI docs at `/docs`
- **Frontend:** single-file vanilla JS + Chart.js dashboard, no build step, served by FastAPI's `StaticFiles`
- **Tests:** pytest — 106 tests covering every DSA module in isolation (including randomized cross-checks against slow reference implementations) plus full API integration tests
- **CI:** GitHub Actions, matrix-tested on Python 3.10 / 3.11 / 3.12

## Getting started

```bash
git clone https://github.com/Suryanshu24052006/Project-Stock-and-sell.git
cd Project-Stock-and-sell
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Then open:
- **Dashboard:** http://127.0.0.1:8000/app/
- **API docs (Swagger):** http://127.0.0.1:8000/docs

The dashboard and API are served from the same FastAPI process (same-origin), so there's nothing else to run.

## Running tests

```bash
pytest -v
```

All price data is synthetic and seeded (`app/data/seed_data.py`), so both the app and the test suite are fully reproducible — no live market data dependency.

## Project structure

```
Project-Stock-and-sell/
├── app/
│   ├── main.py                  FastAPI app + static frontend mount
│   ├── models.py                Pydantic request/response schemas (input caps live here)
│   ├── data/seed_data.py        Reproducible synthetic price history
│   ├── dsa/                     The seven structures, unit-testable in isolation
│   └── routers/                 stocks · portfolio · analytics · watchlist
├── tests/                       106 tests: one file per DSA module + API integration
├── frontend/index.html          Dashboard — one section per feature
├── .github/workflows/ci.yml     Matrix-tested CI
└── requirements.txt
```

## Design notes (the honest version)

- **Knapsack units are abstract**, not currency — cost/risk/budget are small integers so the DP table stays exact and fast. A production system would discretize real budgets into buckets; the API caps inputs (`budget ≤ 200`, `risk_limit ≤ 100`) to keep the demo-scale DP table small.
- **The MST diversification tool is a heuristic**, explicitly labelled as such in its own API response — it finds a low-redundancy spanning structure over correlation, which is a useful signal but is not a substitute for real mean-variance portfolio optimization.
- **The LRU cache is hand-built** (hashmap + doubly linked list) rather than `collections.OrderedDict`, because the goal here is showing the O(1) mechanics work, not just calling a library that already does it.

## Roadmap

- Persist NAV/watchlist state (currently in-memory, resets on restart)
- Real trade-day reconstruction for the cooldown/fee/k-transaction DP variants (currently profit-only)
- Swap the O(V²) Prim's for a heap-based version once portfolio sizes justify it
