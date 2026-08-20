"""LRU-backed 'recently viewed tickers' watchlist."""
from fastapi import APIRouter, HTTPException

from app.data import seed_data
from app.dsa.lru_cache import LRUCache
from app.models import WatchlistResponse

router = APIRouter(prefix="/watchlist", tags=["watchlist"])

WATCHLIST_CAPACITY = 5
_watchlist = LRUCache(WATCHLIST_CAPACITY)


def reset_watchlist() -> None:
    """Used by the tests to get a clean watchlist between cases."""
    global _watchlist
    _watchlist = LRUCache(WATCHLIST_CAPACITY)


@router.post("/view/{symbol}", response_model=WatchlistResponse)
def view(symbol: str) -> WatchlistResponse:
    symbol = symbol.upper()
    if symbol not in seed_data.PRICE_HISTORY:
        raise HTTPException(status_code=404, detail=f"Unknown ticker: {symbol}")
    _watchlist.put(symbol, True)
    return WatchlistResponse(
        recently_viewed=_watchlist.keys_in_order(), capacity=WATCHLIST_CAPACITY
    )


@router.get("", response_model=WatchlistResponse)
@router.get("/", response_model=WatchlistResponse)
def current() -> WatchlistResponse:
    # Read-only: uses keys_in_order rather than get(), so inspecting the
    # watchlist does not itself reorder it.
    return WatchlistResponse(
        recently_viewed=_watchlist.keys_in_order(), capacity=WATCHLIST_CAPACITY
    )
