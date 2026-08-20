"""Price tape, monotonic-stack technical readouts, and the leaderboard."""
from fastapi import APIRouter, HTTPException, Query

from app.data import seed_data
from app.dsa.heap_utils import top_gainers, top_losers
from app.dsa.monotonic_stack import days_until_higher, stock_span
from app.models import (
    MoversResponse,
    PriceSeries,
    ResistanceResponse,
    SpanResponse,
    TickerList,
)

router = APIRouter(prefix="/stocks", tags=["stocks"])


def _prices(symbol: str):
    try:
        return seed_data.get_prices(symbol.upper())
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown ticker: {symbol}")


@router.get("", response_model=TickerList)
@router.get("/", response_model=TickerList)
def list_tickers() -> TickerList:
    return TickerList(tickers=seed_data.TICKERS)


# NOTE: this route is declared before /{symbol}/... so that the literal
# path "movers" is never captured as a ticker symbol.
@router.get("/movers/top", response_model=MoversResponse)
def movers(k: int = Query(default=3, ge=1, le=20)) -> MoversResponse:
    changes = seed_data.pct_change_today()
    return MoversResponse(gainers=top_gainers(changes, k), losers=top_losers(changes, k))


@router.get("/{symbol}/prices", response_model=PriceSeries)
def prices(symbol: str) -> PriceSeries:
    return PriceSeries(symbol=symbol.upper(), prices=_prices(symbol))


@router.get("/{symbol}/span", response_model=SpanResponse)
def span(symbol: str) -> SpanResponse:
    return SpanResponse(symbol=symbol.upper(), span=stock_span(_prices(symbol)))


@router.get("/{symbol}/resistance", response_model=ResistanceResponse)
def resistance(symbol: str) -> ResistanceResponse:
    return ResistanceResponse(
        symbol=symbol.upper(), days_until_higher=days_until_higher(_prices(symbol))
    )
