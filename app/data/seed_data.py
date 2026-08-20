"""
Reproducible synthetic price history.

This file was empty in the first pass, which meant the entire app had no
data source: every router that imports it, and every "reproducible price
tape" claim in the README, rested on nothing.

Prices are generated from a fixed seed with a per-ticker drift and
volatility, so the dashboard, the tests and CI all see byte-identical
numbers on every run and on every machine. No live market dependency.
"""
import random
from typing import Dict, List

SEED = 20240517
TRADING_DAYS = 120

# symbol -> (starting price, daily drift, daily volatility)
_PROFILES = {
    "AAPL": (182.0, 0.0009, 0.014),
    "GOOG": (141.0, 0.0007, 0.016),
    "MSFT": (402.0, 0.0011, 0.012),
    "TSLA": (176.0, -0.0004, 0.034),
    "AMZN": (178.0, 0.0008, 0.019),
    "KO": (60.0, 0.0002, 0.007),
    "JPM": (196.0, 0.0005, 0.011),
    "NVDA": (880.0, 0.0021, 0.031),
}

TICKERS: List[str] = list(_PROFILES)


def _generate() -> Dict[str, List[float]]:
    rng = random.Random(SEED)
    history: Dict[str, List[float]] = {}
    for symbol, (start, drift, vol) in _PROFILES.items():
        price = start
        series = [round(price, 2)]
        for _ in range(TRADING_DAYS - 1):
            shock = rng.gauss(drift, vol)
            # Clamp the shock so a fat tail can never drive a price to or
            # below zero, which would make daily_returns undefined.
            shock = max(-0.25, min(0.25, shock))
            price = max(0.01, price * (1.0 + shock))
            series.append(round(price, 2))
        history[symbol] = series
    return history


PRICE_HISTORY: Dict[str, List[float]] = _generate()


def get_prices(symbol: str) -> List[float]:
    """Price tape for a ticker. Raises KeyError for an unknown symbol."""
    return PRICE_HISTORY[symbol]


def pct_change_today() -> Dict[str, float]:
    """Last-day percentage move per ticker, used by the leaderboard."""
    out: Dict[str, float] = {}
    for symbol, series in PRICE_HISTORY.items():
        if len(series) < 2 or series[-2] == 0:
            out[symbol] = 0.0
        else:
            out[symbol] = round((series[-1] - series[-2]) / series[-2] * 100, 2)
    return out
