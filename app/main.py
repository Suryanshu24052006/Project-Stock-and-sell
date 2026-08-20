"""
PortLedger — FastAPI application entry point.

Mounts the four routers and serves the single-file dashboard from
`frontend/` at /app/, same-origin with the API so the frontend needs no
CORS configuration and no separate dev server.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.routers import analytics, portfolio, stocks, watchlist

app = FastAPI(
    title="PortLedger",
    description=(
        "A stock & portfolio management engine where every feature is "
        "backed by a specific data structure doing its actual job."
    ),
    version="1.0.0",
)

app.include_router(stocks.router)
app.include_router(portfolio.router)
app.include_router(analytics.router)
app.include_router(watchlist.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/app/")


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.is_dir():
    # Mounted last so it cannot shadow any API route.
    app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
