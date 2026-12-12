"""The live engine behind the website: a FastAPI service that runs the project's real Python code.

    uvicorn api.main:app --reload            # from the repo root; docs at http://localhost:8000/docs

It reads the frozen files in data/processed and results/ once at start-up and never writes anything.
Every calculation goes through the same shared code the project used (common/spread.py,
common/backtester.py, app/lib/pair_lab.py), so the website and the Streamlit app agree exactly.

Endpoints (full, interactive docs at /docs and /redoc):
  GET  /health            is it up, which data it serves, basic counters (for uptime monitors)
  GET  /metrics           requests, errors and latency per endpoint
  GET  /universe          the 100 ETFs and their groups
  POST /lab/pair          screen any two ETFs on a 12-month learning period, then trade them with our rules
  POST /lab/search        screen every pair inside one ETF group
  POST /what-if           replay the train or validation years with different trading rules

The final-test years (2024-2026) can never be re-run with new rules here: /what-if only accepts
train or val, as the frozen-config rule requires.
"""
from __future__ import annotations

import copy
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date
from functools import lru_cache
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator

from api.monitoring import Monitor, RateLimiter
from app.lib import pair_lab as lab
from common import data as common_data
from common.backtester import run_backtest
from common.config import REPO_ROOT, load_config

log = logging.getLogger("engine")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

VERSION = "1.0.0"
monitor = Monitor()
limiter = RateLimiter(int(os.environ.get("RATE_LIMIT_PER_MINUTE", "60")))


class Store:
    """The frozen inputs, loaded once."""
    cfg: dict
    close: pd.DataFrame
    open_: pd.DataFrame
    universe: pd.DataFrame
    pairs: pd.DataFrame
    data_version: str


S = Store()


def load_store() -> None:
    S.cfg = load_config()
    S.close = common_data.load_close()
    S.open_ = common_data.load_open()
    S.universe = common_data.load_universe()
    S.pairs = pd.read_csv(REPO_ROOT / "results" / "pairs" / "selected_pairs.csv")
    vfile = REPO_ROOT / "data" / "processed" / "DATA_VERSION.txt"
    S.data_version = vfile.read_text().splitlines()[0].split(":")[1].strip() if vfile.exists() else "unknown"
    log.info("Loaded %d days x %d ETFs, %d saved pairs", len(S.close), S.close.shape[1], len(S.pairs))


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_store()
    yield


app = FastAPI(
    title="PairsLab engine",
    version=VERSION,
    summary="Live calculations for the ML-assisted ETF pairs arbitrage project (NUS Fintech Society).",
    description=__doc__,
    lifespan=lifespan,
    contact={"name": "Project repository", "url": "https://github.com/ETF-Pair-Arbitrage-ML/PairsTradingProj"},
)
app.add_middleware(GZipMiddleware, minimum_size=2000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- errors and monitoring

def _error(status: int, message: str, request_id: str, extra: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": message, "request_id": request_id, **(extra or {})},
                        headers={"X-Request-ID": request_id})


@app.middleware("http")
async def observe(request: Request, call_next):
    """Give every request an id, rate-limit the expensive endpoints, and time everything."""
    rid = uuid.uuid4().hex[:12]
    request.state.request_id = rid
    route = request.url.path
    t0 = time.perf_counter()
    if request.method == "POST":
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0]
        if not limiter.allow(ip):
            monitor.record(route, 429, time.perf_counter() - t0)
            return _error(429, "Too many requests. Please wait a minute and try again.", rid)
    try:
        response = await call_next(request)
    except Exception as exc:  # anything not caught below: log it with the request id, answer plainly
        log.exception("Unhandled error %s on %s", rid, route)
        monitor.note_error(rid, route, repr(exc))
        monitor.record(route, 500, time.perf_counter() - t0)
        return _error(500, "The engine hit an unexpected error. It has been logged.", rid)
    response.headers["X-Request-ID"] = rid
    monitor.record(route, response.status_code, time.perf_counter() - t0)
    return response


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    where = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    msg = first.get("msg", "Invalid input").removeprefix("Value error, ")
    return _error(422, f"{where}: {msg}" if where else msg, request.state.request_id, {"errors": jsonable_errors(exc)})


def jsonable_errors(exc: RequestValidationError) -> list[dict]:
    return [{"loc": list(e.get("loc", [])), "msg": e.get("msg")} for e in exc.errors()]


@app.exception_handler(ValueError)
async def value_error(request: Request, exc: ValueError):
    """The shared code raises ValueError for impossible requests (too few shared days, and so on)."""
    return _error(422, str(exc), request.state.request_id)


# ---------------------------------------------------------------- helpers

def _f(x) -> float | None:
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if np.isnan(v) or np.isinf(v) else v


def _metrics(m: dict) -> dict:
    keys = ("total_return", "annual_return", "annual_volatility", "sharpe", "max_drawdown", "n_trades",
            "win_rate", "avg_holding_days", "total_net_pnl", "total_transaction_costs", "total_borrow_costs")
    return {k: _f(m.get(k)) for k in keys}


def _dates(idx) -> list[str]:
    return [pd.Timestamp(d).strftime("%Y-%m-%d") for d in idx]


def _tickers() -> set[str]:
    return set(S.universe.ticker)


# ---------------------------------------------------------------- health

class Health(BaseModel):
    status: Literal["ok"]
    version: str
    data_version: str
    first_day: str
    last_day: str
    n_etfs: int
    uptime_seconds: int
    requests: int
    server_errors: int


@app.get("/health", response_model=Health, tags=["monitoring"], summary="Is the engine up?")
def health() -> Health:
    """Cheap check for uptime monitors and the website's "engine online" badge."""
    snap = monitor.snapshot()
    return Health(status="ok", version=VERSION, data_version=S.data_version,
                  first_day=S.close.index.min().strftime("%Y-%m-%d"), last_day=S.close.index.max().strftime("%Y-%m-%d"),
                  n_etfs=S.close.shape[1], uptime_seconds=snap["uptime_seconds"], requests=snap["requests"],
                  server_errors=snap["server_errors"])


@app.get("/metrics", tags=["monitoring"], summary="Requests, errors and latency per endpoint")
def metrics() -> dict:
    """Counters since the last restart: requests, server errors (5xx), rejected requests (4xx),
    and p50/p95 latency in milliseconds over the last 500 calls of each endpoint."""
    return monitor.snapshot()


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {"name": "PairsLab engine", "docs": "/docs", "health": "/health"}


@app.get("/universe", tags=["data"], summary="The 100 ETFs and their groups")
def universe() -> list[dict]:
    first = S.close.apply(lambda s: s.first_valid_index())
    return [{"ticker": t, "group": g, "first_day": first[t].strftime("%Y-%m-%d")}
            for t, g in zip(S.universe.ticker, S.universe.group)]


# ---------------------------------------------------------------- pair lab

class LabPairRequest(BaseModel):
    etf1: str = Field(..., examples=["EEM"], description="First ETF ticker (one of the 100).")
    etf2: str = Field(..., examples=["FXI"], description="Second ETF ticker.")
    formation_end: date = Field(..., examples=["2021-12-31"], description="Last day of the 12-month learning period.")
    trade_months: Literal[3, 6, 9, 12] = Field(6, description="How long to trade after the learning period.")
    cost_mult: float = Field(1.0, ge=0, le=10, description="Trading-cost multiplier (1 = normal costs).")

    @model_validator(mode="after")
    def check(self):
        self.etf1, self.etf2 = self.etf1.upper().strip(), self.etf2.upper().strip()
        if self.etf1 == self.etf2:
            raise ValueError("Pick two different ETFs.")
        if self.formation_end < date(2012, 1, 31):
            raise ValueError("The learning period must end on or after 31 Jan 2012.")
        if self.formation_end > date(2026, 11, 4):
            raise ValueError("The learning period must end by 4 Nov 2026, so there is at least a month to trade.")
        return self


@lru_cache(maxsize=256)
def _lab_pair(a: str, b: str, f_end: date, months: int, cost: float) -> dict:
    last = S.close.index.max()
    f_start = (pd.Timestamp(f_end) - pd.DateOffset(years=1) + pd.Timedelta(days=1)).date()
    t_start = (pd.Timestamp(f_end) + pd.Timedelta(days=1)).date()
    t_end = min((pd.Timestamp(t_start) + pd.DateOffset(months=months) - pd.Timedelta(days=1)), last).date()
    pair = lab.screen_pair(S.close, a, b, f_start, f_end, S.cfg)
    series = lab.lab_series(S.close, pair, f_start, t_end)
    trades, equity, m = lab.lab_backtest(S.close, S.open_, pair, (f_start, f_end), (t_start, t_end), S.cfg, cost)
    return {
        "etf1": a, "etf2": b,
        "periods": {"formation_start": str(f_start), "formation_end": str(f_end),
                    "trading_start": str(t_start), "trading_end": str(t_end)},
        "screen": {"passes": bool(pair["passes"]),
                   "checks": [{"rule": k, "passed": bool(v)} for k, v in pair["checks"].items()],
                   "coint_pvalue": _f(pair["coint_pvalue"]), "beta": _f(pair["beta"]), "alpha": _f(pair["alpha"]),
                   "half_life": _f(pair["half_life"]), "n_crossings": int(pair["n_crossings"]),
                   "n_days": int(pair["n_days"])},
        "series": {"dates": _dates(series.index),
                   "price1": [round(float(v), 3) for v in series.price1_norm],
                   "price2": [round(float(v), 3) for v in series.price2_norm],
                   "z": [_f(round(v, 4)) for v in series.z]},
        "trades": [{"entry_date": _dates([r.entry_date])[0], "exit_date": _dates([r.exit_date])[0],
                    "signal_date": _dates([r.signal_date])[0], "exit_signal_date": _dates([r.exit_signal_date])[0],
                    "direction": int(r.direction), "exit_reason": r.exit_reason, "holding_days": int(r.holding_days),
                    "net_pnl": _f(r.net_pnl), "costs": _f(r.transaction_costs + r.borrow_costs)}
                   for r in trades.itertuples()],
        "equity": {"dates": _dates(equity.index), "values": [round(float(v), 2) for v in equity["equity"]]},
        "metrics": _metrics(m),
    }


@app.post("/lab/pair", tags=["pair lab"], summary="Screen and trade any two ETFs")
def lab_pair(req: LabPairRequest) -> dict:
    """Fits the pair on the 12 months ending `formation_end`, checks it against the project's
    four-rule screen, then trades the following months with the frozen rules and costs.
    The pair is ordered alphabetically, as in the project. Nothing is saved."""
    missing = {req.etf1, req.etf2} - _tickers()
    if missing:
        raise ValueError(f"Unknown ETF: {', '.join(sorted(missing))}. Use one of the 100 in /universe.")
    a, b = sorted([req.etf1, req.etf2])
    return _lab_pair(a, b, req.formation_end, req.trade_months, float(req.cost_mult))


class LabSearchRequest(BaseModel):
    group: Literal["sector", "country", "broad", "bond", "commodity"] = Field(..., examples=["sector"])
    formation_end: date = Field(..., examples=["2021-12-31"])

    @model_validator(mode="after")
    def check(self):
        if not date(2012, 1, 31) <= self.formation_end <= date(2026, 12, 4):
            raise ValueError("The learning period must end between 31 Jan 2012 and 4 Dec 2026.")
        return self


@lru_cache(maxsize=64)
def _lab_search(group: str, f_end: date) -> dict:
    f_start = (pd.Timestamp(f_end) - pd.DateOffset(years=1) + pd.Timedelta(days=1)).date()
    names = S.universe[S.universe.group == group].ticker.tolist()
    found = lab.screen_group(S.close, names, f_start, f_end, S.cfg)
    return {"group": group, "formation_start": str(f_start), "formation_end": str(f_end),
            "n_etfs": len(names), "n_tested": int(len(found)), "n_passed": int(found.passes.sum()),
            "expected_by_luck": round(0.05 * len(found), 1),
            "pairs": [{"etf1": r.etf1, "etf2": r.etf2, "coint_pvalue": _f(r.coint_pvalue), "half_life": _f(r.half_life),
                       "n_crossings": int(r.n_crossings), "beta": _f(r.beta), "passes": bool(r.passes)}
                      for r in found.itertuples()]}


@app.post("/lab/search", tags=["pair lab"], summary="Screen every pair in one ETF group")
def lab_search(req: LabSearchRequest) -> dict:
    """Runs the four-rule screen on every pair inside one group, as the method does inside each cluster.
    At a 5% bar about 5% of pairs pass by luck alone: `expected_by_luck` shows that number."""
    return _lab_search(req.group, req.formation_end)


# ---------------------------------------------------------------- what-if

class WhatIfRequest(BaseModel):
    method: Literal["ml", "coint", "distance"] = Field("ml", description="Which saved pair list to trade.")
    split: Literal["train", "val"] = Field("val", description="Train (2012-2020) or validation (2021-2023). "
                                                                "The test years are locked.")
    cost_mult: float = Field(1.0, ge=0, le=10)
    entry_z: float = Field(2.0, ge=0.5, le=5)
    exit_z: float = Field(0.5, ge=0, le=3)
    stop_z: float = Field(3.5, ge=1, le=10)
    max_hold_days: int = Field(20, ge=1, le=126)

    @model_validator(mode="after")
    def check(self):
        if not self.exit_z < self.entry_z < self.stop_z:
            raise ValueError("Rules must satisfy: take-profit level < entry level < stop level.")
        return self


@lru_cache(maxsize=128)
def _what_if(method, split, cost, entry, exit_, stop, hold) -> dict:
    cfg = copy.deepcopy(S.cfg)
    cfg["signals"].update(entry_z=entry, exit_z=exit_, stop_z=stop, max_hold_days=hold)
    cfg["limits"]["reentry_requires_reset_inside_z"] = entry
    cfg["label"].update(converge_z=exit_, stop_z=stop, horizon_days=hold)
    _, eq, m = run_backtest(S.pairs[S.pairs.method == method], S.close, S.open_, cfg, cost_mult=cost, splits=(split,))
    return {"dates": _dates(eq.index), "equity": [round(float(v), 2) for v in eq["equity"]], "metrics": _metrics(m)}


@app.post("/what-if", tags=["what-if"], summary="Replay past years with different trading rules")
def what_if(req: WhatIfRequest) -> dict:
    """Same shared backtester as the project, with your entry, exit, stop and holding-time rules,
    on the training or validation years only. For learning: nothing is saved, and a better number
    here is not evidence, because it was found by searching on the data it is scored on."""
    return _what_if(req.method, req.split, float(req.cost_mult), float(req.entry_z), float(req.exit_z),
                    float(req.stop_z), int(req.max_hold_days))
