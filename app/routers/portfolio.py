"""Knapsack portfolio allocation and the Fenwick-tree NAV ledger."""
from fastapi import APIRouter, HTTPException, Query

from app.dsa.fenwick_tree import FenwickTree
from app.dsa.knapsack import StockOption, optimize_portfolio
from app.models import (
    NavRangeResponse,
    NavUpdateRequest,
    NavUpdateResponse,
    OptimizeRequest,
    OptimizeResponse,
)

router = APIRouter(prefix="/portfolio", tags=["portfolio"])

# In-memory NAV ledger, one slot per trading day. Resets on restart --
# persistence is on the roadmap, and the README says so.
NAV_DAYS = 365
_nav = FenwickTree(NAV_DAYS)


def reset_nav() -> None:
    """Used by the tests to get a clean ledger between cases."""
    global _nav
    _nav = FenwickTree(NAV_DAYS)


@router.post("/optimize", response_model=OptimizeResponse)
def optimize(req: OptimizeRequest) -> OptimizeResponse:
    symbols = [s.symbol.upper() for s in req.stocks]
    if len(set(symbols)) != len(symbols):
        raise HTTPException(
            status_code=422, detail="candidate symbols must be unique"
        )

    options = [
        StockOption(
            symbol=s.symbol.upper(),
            cost=s.cost,
            risk=s.risk,
            expected_return=s.expected_return,
        )
        for s in req.stocks
    ]
    total, selected = optimize_portfolio(options, req.budget, req.risk_limit)

    by_symbol = {o.symbol: o for o in options}
    return OptimizeResponse(
        selected_symbols=selected,
        expected_return=round(total, 4),
        budget_used=sum(by_symbol[s].cost for s in selected),
        risk_used=sum(by_symbol[s].risk for s in selected),
    )


@router.post("/nav/update", response_model=NavUpdateResponse)
def nav_update(req: NavUpdateRequest) -> NavUpdateResponse:
    if req.day >= NAV_DAYS:
        raise HTTPException(
            status_code=422,
            detail=f"day must be between 0 and {NAV_DAYS - 1}, got {req.day}",
        )
    _nav.update(req.day, req.delta)
    return NavUpdateResponse(
        day=req.day, delta=req.delta, running_total=round(_nav.total(), 4)
    )


@router.get("/nav/range", response_model=NavRangeResponse)
def nav_range(
    start_day: int = Query(ge=0, le=NAV_DAYS - 1),
    end_day: int = Query(ge=0, le=NAV_DAYS - 1),
) -> NavRangeResponse:
    if start_day > end_day:
        raise HTTPException(
            status_code=422,
            detail=f"start_day ({start_day}) must be <= end_day ({end_day})",
        )
    return NavRangeResponse(
        start_day=start_day,
        end_day=end_day,
        net_change=round(_nav.range_sum(start_day, end_day), 4),
    )


@router.post("/nav/reset", response_model=NavRangeResponse)
def nav_reset() -> NavRangeResponse:
    """Clear the ledger. The dashboard calls this before seeding, so a
    page refresh no longer stacks a second copy of the seed deltas on top
    of the first and doubles every reported net change."""
    reset_nav()
    return NavRangeResponse(start_day=0, end_day=NAV_DAYS - 1, net_change=0.0)
