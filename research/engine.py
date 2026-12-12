"""Research-only copy of the shared backtester with switches for post-hoc experiments.

POST-HOC RESEARCH ONLY. Nothing here changes main, common/config.yaml, the frozen model or the
official results. It refuses test windows: every experiment runs on train (2012-2020) and
validation (2021-2023) only.

With every switch at its default, run_variant() reproduces common.backtester.run_backtest exactly
(checked by research/check_engine.py). The switches are:

    cfg overrides     entry_z, exit_z, stop_z, max_hold_days (passed as a modified config copy)
    sizing            "equal_dollar" (frozen rule) or "beta" (hedge-ratio weighted legs, same gross)
    signal_filter     f(ctx) -> bool, decides whether a signal may be traded (cost-aware, VIX, ...)
    hedge             "static" (frozen formation fit), "rolling" (trailing OLS), "kalman"
    pair_filter       f(pairs_df) -> pairs_df, applied before trading (half-life, near-twins, ...)
    hold_halflife_k   if set, each trade's timeout = clip(k x pair half-life, 5, 60) days instead of 20
    sizing "vol"      legs scaled by target_std / pair spread std (clipped 0.5x to 2x), equal dollars
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from common.backtester import TRADE_COLUMNS, make_opp_id, signal_days
from common.data import load_windows
from common.metrics import compute_metrics
from common.spread import SpreadFit, pair_zscore


def with_overrides(cfg: dict, **signals) -> dict:
    out = copy.deepcopy(cfg)
    out["signals"].update(signals)
    return out


# ---------------------------------------------------------------- hedge-ratio variants
def rolling_z(p1: pd.Series, p2: pd.Series, lookback: int) -> tuple[pd.Series, pd.Series]:
    """Trailing OLS of ln p1 on ln p2 over `lookback` days ending at t (no look-ahead).
    Returns (z, beta). z uses the trailing residual mean/std of that fit."""
    y, x = np.log(p1), np.log(p2)
    mx, my = x.rolling(lookback).mean(), y.rolling(lookback).mean()
    cov = (x * y).rolling(lookback).mean() - mx * my
    var = (x * x).rolling(lookback).mean() - mx * mx
    beta = cov / var
    alpha = my - beta * mx
    resid = y - alpha - beta * x
    # residual std of the same regression: sqrt(var_y - beta^2 var_x) with ddof correction
    var_y = (y * y).rolling(lookback).mean() - my * my
    sd = np.sqrt(np.maximum(var_y - beta ** 2 * var, 1e-16) * lookback / (lookback - 2))
    return (resid / sd).rename("z"), beta.rename("beta")


def kalman_z(p1: pd.Series, p2: pd.Series, delta: float = 1e-5, ve: float = 1e-3) -> tuple[pd.Series, pd.Series]:
    """Kalman filter on ln p1 = beta * ln p2 + alpha (time-varying). z = forecast error / its std.
    Each day's z uses only that day's and earlier prices."""
    y, x = np.log(p1).to_numpy(), np.log(p2).to_numpy()
    n = len(y)
    th = np.zeros(2)
    P = np.zeros((2, 2))
    Vw = delta / (1 - delta) * np.eye(2)
    z, b = np.full(n, np.nan), np.full(n, np.nan)
    e_hist = np.full(n, np.nan)
    for t in range(n):
        if not (np.isfinite(y[t]) and np.isfinite(x[t])):
            continue
        F = np.array([x[t], 1.0])
        R = P + Vw
        yhat = F @ th
        Q = F @ R @ F + ve
        e = y[t] - yhat
        z[t] = e / np.sqrt(Q)
        e_hist[t] = e
        b[t] = th[0]
        K = R @ F / Q
        th = th + K * e
        P = R - np.outer(K, F) @ R
    # z = today's forecast error over the std of the last 60 forecast errors (past data only).
    # Dividing by sqrt(Q) alone gave almost no |z| > 2 days, because the filter absorbs the gap.
    e = pd.Series(e_hist, index=p1.index)
    zz = e / e.rolling(60).std()
    zz.iloc[:60] = np.nan
    return zz.rename("z"), pd.Series(b, index=p1.index, name="beta")


@dataclass
class _Pos:
    trade_id: int
    pair_key: tuple
    row: dict
    direction: int
    signal_pos: int
    entry_pos: int
    shares1: float
    shares2: float
    entry_price1: float
    entry_price2: float
    entry_cost: float
    borrow: float = 0.0
    exit_signal_pos: int | None = None
    exit_reason: str | None = None
    extra: dict = field(default_factory=dict)


def _fit_from_row(row) -> SpreadFit:
    return SpreadFit(alpha=float(row["alpha"]), beta=float(row["beta"]),
                     spread_mean=float(row["spread_mean"]), spread_std=float(row["spread_std"]), n_obs=0)


def _run_window(win, pairs, close, open_, cfg, cost_mult, probs, threshold, equity_start, next_id, v):
    s, lim, c = cfg["signals"], cfg["limits"], cfg["costs"]
    n_slots, notional = cfg["sizing"]["n_slots"], cfg["sizing"]["leg_notional"]
    tc = c["transaction_cost_rate"] * cost_mult
    borrow_daily = c["borrow_fee_annual"] / c["trading_days_per_year"] * cost_mult
    sizing, hedge, sig_filter = v.get("sizing", "equal_dollar"), v.get("hedge", "static"), v.get("signal_filter")
    hl_k = v.get("hold_halflife_k")

    days = close.loc[win.trading_start:win.trading_end].index
    prev_day = close.index[close.index.get_loc(days[0]) - 1]
    zdays = days.insert(0, prev_day)

    info = {}
    for _, row in pairs.iterrows():
        key = (row["method"], row["etf1"], row["etf2"])
        if hedge == "static":
            z = pair_zscore(close.loc[zdays, row["etf1"]], close.loc[zdays, row["etf2"]], _fit_from_row(row))
            beta = pd.Series(float(row["beta"]), index=zdays)
        else:
            hist = close.loc[win.formation_start:win.trading_end, [row["etf1"], row["etf2"]]]
            if hedge == "rolling":
                zz, bb = rolling_z(hist[row["etf1"]], hist[row["etf2"]], v.get("lookback", 60))
            else:
                # observation noise defaults to the formation spread variance (formation data only)
                ve = v.get("ve") or float(row["spread_std"]) ** 2
                zz, bb = kalman_z(hist[row["etf1"]], hist[row["etf2"]], v.get("delta", 1e-5), ve)
            z, beta = zz.reindex(zdays), bb.reindex(zdays)
        sig = signal_days(z, s["entry_z"])
        info[key] = {"row": row.to_dict(), "z": z.iloc[1:].to_numpy(), "sig": sig.iloc[1:].to_numpy(),
                     "beta": beta.iloc[1:].to_numpy()}

    c1, o1 = close.loc[days], open_.loc[days]
    cash_pnl = 0.0
    open_pos: list[_Pos] = []
    pending = []
    blocked: set = set()
    trades, equity = [], []
    last = len(days) - 1

    def close_position(pos, pos_idx, prices, reason, exit_signal_pos):
        nonlocal cash_pnl
        r = pos.row
        p1, p2 = float(prices[r["etf1"]]), float(prices[r["etf2"]])
        gross = pos.shares1 * (p1 - pos.entry_price1) + pos.shares2 * (p2 - pos.entry_price2)
        exit_cost = tc * (abs(pos.shares1) * p1 + abs(pos.shares2) * p2)
        tcost = pos.entry_cost + exit_cost
        net = gross - tcost - pos.borrow
        cash_pnl += gross - exit_cost
        trades.append({
            "trade_id": pos.trade_id, "opp_id": pos.extra["opp_id"], "window_id": win.window_id,
            "split": win.split, "method": r["method"], "etf1": r["etf1"], "etf2": r["etf2"],
            "direction": pos.direction, "signal_date": days[pos.signal_pos],
            "signal_z": float(info[pos.pair_key]["z"][pos.signal_pos]), "prob": pos.extra["prob"],
            "entry_date": days[pos.entry_pos], "entry_price1": pos.entry_price1,
            "entry_price2": pos.entry_price2, "shares1": pos.shares1, "shares2": pos.shares2,
            "exit_signal_date": days[exit_signal_pos], "exit_date": days[pos_idx],
            "exit_price1": p1, "exit_price2": p2, "exit_reason": reason,
            "exit_z": float(info[pos.pair_key]["z"][exit_signal_pos]),
            "holding_days": pos_idx - pos.entry_pos + (1 if reason == "window_end" else 0),
            "gross_pnl": gross, "transaction_costs": tcost, "borrow_costs": pos.borrow,
            "net_pnl": net, "return_on_notional": net / notional,
        })
        if reason == "stop" and lim["block_pair_after_stop"]:
            blocked.add(pos.pair_key)

    for d in range(len(days)):
        for pos in [p for p in open_pos if p.exit_signal_pos is not None]:
            close_position(pos, d, o1.iloc[d], pos.exit_reason, pos.exit_signal_pos)
            open_pos.remove(pos)
        for key, sig_pos, prob in pending:
            r = info[key]["row"]
            p1, p2 = float(o1.iloc[d][r["etf1"]]), float(o1.iloc[d][r["etf2"]])
            if not (np.isfinite(p1) and np.isfinite(p2) and p1 > 0 and p2 > 0):
                continue
            direction = -1 if info[key]["z"][sig_pos] > 0 else 1
            if sizing == "beta":
                b = abs(float(info[key]["beta"][sig_pos]))
                n1, n2 = 2 * notional / (1 + b), 2 * notional * b / (1 + b)
            elif sizing == "vol":
                f = float(np.clip(v.get("target_std", 0.01) / float(r["spread_std"]), 0.5, 2.0))
                n1 = n2 = notional * f
            else:
                n1 = n2 = notional
            sh1, sh2 = direction * n1 / p1, -direction * n2 / p2
            entry_cost = tc * (n1 + n2)
            cash_pnl -= entry_cost
            pos = _Pos(trade_id=next_id, pair_key=key, row=r, direction=direction, signal_pos=sig_pos,
                       entry_pos=d, shares1=sh1, shares2=sh2, entry_price1=p1, entry_price2=p2,
                       entry_cost=entry_cost,
                       extra={"opp_id": make_opp_id(win.window_id, r["method"], r["etf1"], r["etf2"],
                                                    days[sig_pos]), "prob": prob,
                              "max_hold": (int(np.clip(round(hl_k * float(r["half_life"])), 5, 60))
                                           if hl_k else s["max_hold_days"])})
            next_id += 1
            open_pos.append(pos)
        pending = []

        px = c1.iloc[d]
        for pos in open_pos:
            r = pos.row
            short_value = (abs(pos.shares1) * px[r["etf1"]] if pos.shares1 < 0 else 0.0) + \
                          (abs(pos.shares2) * px[r["etf2"]] if pos.shares2 < 0 else 0.0)
            fee = borrow_daily * float(short_value)
            pos.borrow += fee
            cash_pnl -= fee
        if d == last:
            for pos in list(open_pos):
                close_position(pos, d, px, "window_end", d)
                open_pos.remove(pos)
        else:
            for pos in open_pos:
                if pos.exit_signal_pos is not None:
                    continue
                az = abs(info[pos.pair_key]["z"][d])
                if az <= s["exit_z"]:
                    pos.exit_signal_pos, pos.exit_reason = d, "converge"
                elif az >= s["stop_z"]:
                    pos.exit_signal_pos, pos.exit_reason = d, "stop"
                elif d - pos.signal_pos >= pos.extra["max_hold"]:
                    pos.exit_signal_pos, pos.exit_reason = d, "timeout"

        unreal = sum(p.shares1 * (px[p.row["etf1"]] - p.entry_price1) +
                     p.shares2 * (px[p.row["etf2"]] - p.entry_price2) for p in open_pos)
        equity.append(equity_start + cash_pnl + unreal)

        if d == last:
            continue
        staying = [p for p in open_pos if p.exit_signal_pos is None]
        free = n_slots - len(staying)
        if free <= 0:
            continue
        busy = {p.pair_key for p in open_pos}
        etf_count: dict = {}
        for p in staying:
            for t in (p.row["etf1"], p.row["etf2"]):
                etf_count[t] = etf_count.get(t, 0) + 1
        cands = []
        for key, vv in info.items():
            if not vv["sig"][d] or key in busy or key in blocked:
                continue
            r = vv["row"]
            prob = np.nan
            if probs is not None:
                prob = probs.get(make_opp_id(win.window_id, r["method"], r["etf1"], r["etf2"], days[d]), np.nan)
                if not (prob >= threshold):
                    continue
            if sig_filter is not None and not sig_filter({"row": r, "z": float(vv["z"][d]), "date": days[d],
                                                          "beta": float(vv["beta"][d]), "cfg": cfg,
                                                          "cost_mult": cost_mult}):
                continue
            score = prob if probs is not None else abs(vv["z"][d])
            cands.append((score, abs(vv["z"][d]), key, prob))
        cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
        for _, _, key, prob in cands:
            if free <= 0:
                break
            e1, e2 = key[1], key[2]
            if etf_count.get(e1, 0) >= lim["max_open_per_etf"] or etf_count.get(e2, 0) >= lim["max_open_per_etf"]:
                continue
            pending.append((key, d, prob))
            etf_count[e1] = etf_count.get(e1, 0) + 1
            etf_count[e2] = etf_count.get(e2, 0) + 1
            free -= 1

    return trades, pd.Series(equity, index=days, name="equity"), next_id


def run_variant(pairs_df, close, open_, cfg, splits=("val",), cost_mult=1.0, predictions=None,
                threshold=None, windows=None, second_look=False, **variant):
    # Only research/06_second_look.py may pass second_look=True, once, for the one variant picked on
    # train (2012-2020). Its numbers are labelled "second look", never a clean test.
    if "test" in splits and not second_look:
        raise ValueError("Research engine never touches the test windows.")
    pf = variant.get("pair_filter")
    if pf is not None:
        pairs_df = pf(pairs_df)
    windows = load_windows() if windows is None else windows
    windows = windows[windows["split"].isin(splits)].sort_values("trading_start")
    probs = dict(zip(predictions["opp_id"], predictions["prob"])) if predictions is not None else None
    start = float(cfg["sizing"]["starting_capital"])
    all_trades, curves, next_id, eq = [], [], 1, start
    for win in windows.itertuples():
        pw = pairs_df[pairs_df["window_id"] == win.window_id]
        if len(pw):
            trades, curve, next_id = _run_window(win, pw, close, open_, cfg, cost_mult, probs, threshold,
                                                 eq, next_id, variant)
        else:
            days = close.loc[win.trading_start:win.trading_end].index
            trades, curve = [], pd.Series(eq, index=days, name="equity")
        all_trades += trades
        curves.append(curve.to_frame().assign(window_id=win.window_id, split=win.split))
        eq = float(curve.iloc[-1])
    trades = pd.DataFrame(all_trades, columns=TRADE_COLUMNS)
    equity = pd.concat(curves)
    equity.index.name = "date"
    m = compute_metrics(trades, equity, cfg, spy=close["SPY"])
    return trades, equity, m
