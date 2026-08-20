"""
Pydantic v2 request/response schemas.

Validation limits live here rather than in the routers so that the caps
the README promises (budget <= 200, risk_limit <= 100, to keep the
knapsack DP table small) are enforced in one place and show up in the
generated OpenAPI schema.
"""
from typing import List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, model_validator

Strategy = Literal["single", "unlimited", "cooldown", "fee", "k_transactions"]


# ---------- stocks ----------
class TickerList(BaseModel):
    tickers: List[str]


class PriceSeries(BaseModel):
    symbol: str
    prices: List[float]


class SpanResponse(BaseModel):
    symbol: str
    span: List[int]


class ResistanceResponse(BaseModel):
    symbol: str
    days_until_higher: List[int]


class MoversResponse(BaseModel):
    gainers: List[Tuple[str, float]]
    losers: List[Tuple[str, float]]


# ---------- analytics: trade simulator ----------
class OptimalTradesRequest(BaseModel):
    symbol: str
    strategy: Strategy
    fee: Optional[float] = Field(default=None, ge=0, le=1000)
    k: Optional[int] = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def _require_strategy_params(self) -> "OptimalTradesRequest":
        if self.strategy == "fee" and self.fee is None:
            raise ValueError("strategy 'fee' requires a 'fee' value")
        if self.strategy == "k_transactions" and self.k is None:
            raise ValueError("strategy 'k_transactions' requires a 'k' value")
        return self


class OptimalTradesResponse(BaseModel):
    symbol: str
    strategy: Strategy
    max_profit: float
    trades: List[Tuple[int, int]] = []
    note: Optional[str] = None


# ---------- portfolio: knapsack ----------
class StockOptionIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=12)
    cost: int = Field(ge=0, le=200)
    risk: int = Field(ge=0, le=100)
    expected_return: float


class OptimizeRequest(BaseModel):
    stocks: List[StockOptionIn] = Field(min_length=1, max_length=40)
    budget: int = Field(ge=0, le=200)
    risk_limit: int = Field(ge=0, le=100)


class OptimizeResponse(BaseModel):
    selected_symbols: List[str]
    expected_return: float
    budget_used: int
    risk_used: int


# ---------- portfolio: NAV ledger ----------
class NavUpdateRequest(BaseModel):
    day: int = Field(ge=0)
    delta: float


class NavUpdateResponse(BaseModel):
    day: int
    delta: float
    running_total: float


class NavRangeResponse(BaseModel):
    start_day: int
    end_day: int
    net_change: float


# ---------- analytics: diversification ----------
class DiversifyRequest(BaseModel):
    symbols: List[str] = Field(min_length=2, max_length=20)

    @model_validator(mode="after")
    def _reject_duplicates(self) -> "DiversifyRequest":
        # The MST builder rejects duplicates too, but catching it here
        # turns a 500 into a clean 422 with a useful message.
        if len(set(self.symbols)) != len(self.symbols):
            raise ValueError("symbols must be unique")
        return self


class TreeEdge(BaseModel):
    stock_a: str
    stock_b: str
    correlation: float


class DiversifyResponse(BaseModel):
    tree_edges: List[TreeEdge]
    total_correlation: float
    note: str


# ---------- watchlist ----------
class WatchlistResponse(BaseModel):
    recently_viewed: List[str]
    capacity: int
