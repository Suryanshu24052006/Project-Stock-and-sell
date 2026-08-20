"""Trade simulator (DP) and diversification recommender (correlation MST)."""
from fastapi import APIRouter, HTTPException

from app.data import seed_data
from app.dsa.dp_trading import (
    max_profit_cooldown,
    max_profit_fee,
    max_profit_k_transactions,
    max_profit_single,
    max_profit_unlimited_with_trades,
)
from app.dsa.mst_diversification import (
    build_diversification_tree,
    compute_correlation_matrix,
    daily_returns,
)
from app.models import (
    DiversifyRequest,
    DiversifyResponse,
    OptimalTradesRequest,
    OptimalTradesResponse,
    TreeEdge,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])

# The cooldown / fee / k-transaction recurrences return a profit only --
# reconstructing the actual trade days for those is on the roadmap. Saying
# so in the response is what keeps an empty `trades` list from reading as
# "the optimal strategy is to do nothing".
_PROFIT_ONLY = (
    "This strategy reports total profit only; per-trade day reconstruction "
    "is not implemented for it yet."
)


@router.post("/optimal-trades", response_model=OptimalTradesResponse)
def optimal_trades(req: OptimalTradesRequest) -> OptimalTradesResponse:
    try:
        prices = seed_data.get_prices(req.symbol.upper())
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown ticker: {req.symbol}")

    if req.strategy == "single":
        profit, trade = max_profit_single(prices)
        return OptimalTradesResponse(
            symbol=req.symbol.upper(),
            strategy=req.strategy,
            max_profit=round(profit, 2),
            trades=[trade] if trade else [],
            note=None if trade else "No profitable single transaction exists on this tape.",
        )

    if req.strategy == "unlimited":
        profit, trades = max_profit_unlimited_with_trades(prices)
        return OptimalTradesResponse(
            symbol=req.symbol.upper(),
            strategy=req.strategy,
            max_profit=round(profit, 2),
            trades=trades,
        )

    if req.strategy == "cooldown":
        profit = max_profit_cooldown(prices)
    elif req.strategy == "fee":
        profit = max_profit_fee(prices, req.fee)
    else:  # k_transactions
        profit = max_profit_k_transactions(prices, req.k)

    return OptimalTradesResponse(
        symbol=req.symbol.upper(),
        strategy=req.strategy,
        max_profit=round(profit, 2),
        trades=[],
        note=_PROFIT_ONLY,
    )


@router.post("/diversify", response_model=DiversifyResponse)
def diversify(req: DiversifyRequest) -> DiversifyResponse:
    symbols = [s.upper() for s in req.symbols]
    if len(set(symbols)) != len(symbols):
        raise HTTPException(
            status_code=422, detail="symbols must be unique (case-insensitively)"
        )

    returns = {}
    for symbol in symbols:
        try:
            returns[symbol] = daily_returns(seed_data.get_prices(symbol))
        except KeyError:
            raise HTTPException(status_code=404, detail=f"Unknown ticker: {symbol}")

    correlation = compute_correlation_matrix(returns)
    edges = build_diversification_tree(symbols, correlation)

    return DiversifyResponse(
        tree_edges=[
            TreeEdge(stock_a=a, stock_b=b, correlation=round(w, 4)) for a, b, w in edges
        ],
        total_correlation=round(sum(w for _, _, w in edges), 4),
        note=(
            "Heuristic, not a mean-variance optimizer: this is the spanning "
            "structure of least absolute correlation over the selected set. "
            "It shows where redundancy is lowest, not an optimal weighting."
        ),
    )
