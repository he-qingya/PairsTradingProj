"""The shared backtester (team plan, B1 Step 3). Every strategy runs through this one engine.

    trades, equity, metrics = run_backtest(pairs_df, close, open_, config,
                                           predictions=None, threshold=None, cost_mult=1.0)

It follows the 7 locked rules (A3) exactly:

Rule 1  z comes from common/spread.py with alpha, beta, mean and std taken from pairs_df,
        which were fitted on the formation window only.
Rule 2  10 slots of USD 1,000. Each trade is USD 1,000 long the cheap ETF and USD 1,000 short
        the rich one. z > +2: short etf1, buy etf2 (direction -1). z < -2: buy etf1, short etf2 (+1).
Rule 3  Signal at day t's close, fill at day t+1's open. Exit at the next open after the first of
        |z| <= 0.5 (converge), |z| >= 3.5 (stop) or 20 trading days since the signal (timeout).
        Anything still open on the window's last day closes at that day's close.
Rule 4  One open trade per pair. A pair re-enters only after |z| has been back inside 2 and
        stretched out again, so a signal is a day where |z| moves from <= 2 to > 2. After a stop the
        pair is blocked for the rest of the window. At most 2 open trades per ETF. When signals
        outnumber free slots, take the highest model probability (ML) or the highest |z| (baselines).
        A signal that misses out is gone; the pair waits for its next crossing.
Rule 6  0.05% of each leg's traded value on every buy and sell, plus 1% a year (/252) on the short
        leg's value at each close it is held. cost_mult scales both (2x and 4x stress tests).
Rule 7  Windows trade one after another in one account. Test windows are skipped unless
        include_test=True, so nobody runs the final test by accident (it runs once, after the freeze).

ML strategy: pass predictions (columns opp_id, prob) and a threshold. A signal is taken only if its
prob >= threshold. opp_id is built with make_opp_id(), which Qingya's opportunities file must use too.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from common.data import load_windows
from common.spread import SpreadFit, pair_zscore

TRADE_COLUMNS = ["trade_id", "opp_id", "window_id", "split", "method", "etf1", "etf2", "direction",
                 "signal_date", "signal_z", "prob", "entry_date", "entry_price1", "entry_price2",
                 "shares1", "shares2", "exit_signal_date", "exit_date", "exit_price1", "exit_price2",
                 "exit_reason", "exit_z", "holding_days", "gross_pnl", "transaction_costs",
                 "borrow_costs", "net_pnl", "return_on_notional"]


def make_opp_id(window_id: str, method: str, etf1: str, etf2: str, signal_date) -> str:
    """One shared id for an opportunity, e.g. 'W01_ml_XLE_XOP_20120305'."""
    return f"{window_id}_{method}_{etf1}_{etf2}_{pd.Timestamp(signal_date):%Y%m%d}"


def signal_days(z: pd.Series, entry_z: float) -> pd.Series:
    """True on days where |z| moves from <= entry_z to > entry_z (the start of an excursion).

    z should start one day before trading (formation's last day), so a stretch that is already
    open on the first trading day only counts if it began that day.
    """
    a = z.abs()
    return (a > entry_z) & (a.shift(1) <= entry_z)


def first_exit(z: pd.Series, signal_pos: int, cfg: dict, last_pos: int | None = None):
    """Where a trade signalled at position signal_pos would exit, by Rules 3 and 5.

    Looks at the closes after the signal day. Returns (exit_signal_pos, reason) where reason is
    'converge', 'stop', 'timeout' or 'window_end'. The fill is at the open after exit_signal_pos,
    except 'window_end', which fills at that day's close.
    Rule 5's label is simply reason == 'converge'.
    """
    s = cfg["signals"]
    last_pos = len(z) - 1 if last_pos is None else last_pos
    a = z.abs().to_numpy()
    for p in range(signal_pos + 1, last_pos + 1):
        if a[p] <= s["exit_z"]:
            return p, "converge"
        if a[p] >= s["stop_z"]:
            return p, "stop"
        if p - signal_pos >= s["max_hold_days"]:
            return p, "timeout"
    return last_pos, "window_end"


@dataclass
class _Position:
    trade_id: int
    pair_key: tuple
    row: dict
    direction: int           # +1 long etf1 / short etf2, -1 short etf1 / long etf2
    signal_pos: int
    entry_pos: int
    shares1: float           # signed: + long, - short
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
                     spread_mean=float(row["spread_mean"]), spread_std=float(row["spread_std"]),
                     n_obs=0)


def _run_window(win, pairs, close, open_, cfg, cost_mult, probs, threshold, equity_start, next_id):
    """Trade one window. Returns (trades list, daily equity Series, next trade id)."""
    s, lim, c = cfg["signals"], cfg["limits"], cfg["costs"]
    n_slots, notional = cfg["sizing"]["n_slots"], cfg["sizing"]["leg_notional"]
    tc = c["transaction_cost_rate"] * cost_mult
    borrow_daily = c["borrow_fee_annual"] / c["trading_days_per_year"] * cost_mult

    days = close.loc[win.trading_start:win.trading_end].index
    prev_day = close.index[close.index.get_loc(days[0]) - 1]
    zdays = days.insert(0, prev_day)  # one formation day first, for the crossing check

    # z and signal days for every pair in this window
    info = {}
    for _, row in pairs.iterrows():
        key = (row["method"], row["etf1"], row["etf2"])
        z = pair_zscore(close.loc[zdays, row["etf1"]], close.loc[zdays, row["etf2"]], _fit_from_row(row))
        sig = signal_days(z, s["entry_z"])
        info[key] = {"row": row.to_dict(), "z": z.iloc[1:].to_numpy(), "sig": sig.iloc[1:].to_numpy()}

    c1 = close.loc[days]
    o1 = open_.loc[days]
    cash_pnl = 0.0            # realised P&L in this window
    open_pos: list[_Position] = []
    pending_entries: list[tuple] = []
    blocked: set = set()
    trades, equity = [], []
    last = len(days) - 1

    def close_position(pos: _Position, pos_idx: int, prices: pd.Series, reason: str, exit_signal_pos: int):
        nonlocal cash_pnl
        r = pos.row
        p1, p2 = float(prices[r["etf1"]]), float(prices[r["etf2"]])
        gross = pos.shares1 * (p1 - pos.entry_price1) + pos.shares2 * (p2 - pos.entry_price2)
        exit_cost = tc * (abs(pos.shares1) * p1 + abs(pos.shares2) * p2)
        tcost = pos.entry_cost + exit_cost
        net = gross - tcost - pos.borrow
        cash_pnl += gross - exit_cost  # entry cost and borrow were already taken from cash
        z_exit = info[pos.pair_key]["z"][exit_signal_pos]
        trades.append({
            "trade_id": pos.trade_id, "opp_id": pos.extra["opp_id"], "window_id": win.window_id,
            "split": win.split, "method": r["method"], "etf1": r["etf1"], "etf2": r["etf2"],
            "direction": pos.direction, "signal_date": days[pos.signal_pos],
            "signal_z": float(info[pos.pair_key]["z"][pos.signal_pos]), "prob": pos.extra["prob"],
            "entry_date": days[pos.entry_pos], "entry_price1": pos.entry_price1,
            "entry_price2": pos.entry_price2, "shares1": pos.shares1, "shares2": pos.shares2,
            "exit_signal_date": days[exit_signal_pos], "exit_date": days[pos_idx],
            "exit_price1": p1, "exit_price2": p2, "exit_reason": reason, "exit_z": float(z_exit),
            "holding_days": pos_idx - pos.entry_pos + (1 if reason == "window_end" else 0),
            "gross_pnl": gross, "transaction_costs": tcost, "borrow_costs": pos.borrow,
            "net_pnl": net, "return_on_notional": net / notional,
        })
        if reason == "stop" and lim["block_pair_after_stop"]:
            blocked.add(pos.pair_key)

    for d in range(len(days)):
        # 1) open of day d: pending exits first (they free slots), then pending entries
        for pos in [p for p in open_pos if p.exit_signal_pos is not None]:
            close_position(pos, d, o1.iloc[d], pos.exit_reason, pos.exit_signal_pos)
            open_pos.remove(pos)
        for key, sig_pos, prob in pending_entries:
            r = info[key]["row"]
            p1, p2 = float(o1.iloc[d][r["etf1"]]), float(o1.iloc[d][r["etf2"]])
            if not (np.isfinite(p1) and np.isfinite(p2) and p1 > 0 and p2 > 0):
                continue
            direction = -1 if info[key]["z"][sig_pos] > 0 else 1
            sh1, sh2 = direction * notional / p1, -direction * notional / p2
            entry_cost = tc * 2 * notional
            cash_pnl -= entry_cost
            pos = _Position(trade_id=next_id, pair_key=key, row=r, direction=direction,
                            signal_pos=sig_pos, entry_pos=d, shares1=sh1, shares2=sh2,
                            entry_price1=p1, entry_price2=p2, entry_cost=entry_cost,
                            extra={"opp_id": make_opp_id(win.window_id, r["method"], r["etf1"], r["etf2"],
                                                         days[sig_pos]), "prob": prob})
            next_id += 1
            open_pos.append(pos)
        pending_entries = []

        # 2) close of day d: borrow fee, exits, mark to market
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
                elif d - pos.signal_pos >= s["max_hold_days"]:
                    pos.exit_signal_pos, pos.exit_reason = d, "timeout"

        unreal = sum(p.shares1 * (px[p.row["etf1"]] - p.entry_price1) +
                     p.shares2 * (px[p.row["etf2"]] - p.entry_price2) for p in open_pos)
        equity.append(equity_start + cash_pnl + unreal)

        # 3) new entry signals at close of day d, filled at d+1's open
        if d == last:
            continue
        staying = [p for p in open_pos if p.exit_signal_pos is None]
        free = n_slots - len(staying)
        if free <= 0:
            continue
        busy_pairs = {p.pair_key for p in open_pos}
        etf_count: dict = {}
        for p in staying:
            for t in (p.row["etf1"], p.row["etf2"]):
                etf_count[t] = etf_count.get(t, 0) + 1
        cands = []
        for key, v in info.items():
            if not v["sig"][d] or key in busy_pairs or key in blocked:
                continue
            prob = np.nan
            if probs is not None:
                r = v["row"]
                prob = probs.get(make_opp_id(win.window_id, r["method"], r["etf1"], r["etf2"], days[d]), np.nan)
                if not (prob >= threshold):
                    continue
            score = prob if probs is not None else abs(v["z"][d])
            cands.append((score, abs(v["z"][d]), key, prob))
        cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
        for _, _, key, prob in cands:
            if free <= 0:
                break
            e1, e2 = key[1], key[2]
            if etf_count.get(e1, 0) >= lim["max_open_per_etf"] or etf_count.get(e2, 0) >= lim["max_open_per_etf"]:
                continue
            pending_entries.append((key, d, prob))
            etf_count[e1] = etf_count.get(e1, 0) + 1
            etf_count[e2] = etf_count.get(e2, 0) + 1
            free -= 1

    return trades, pd.Series(equity, index=days, name="equity"), next_id


def run_backtest(pairs_df: pd.DataFrame, close: pd.DataFrame, open_: pd.DataFrame, config: dict,
                 predictions: pd.DataFrame | None = None, threshold: float | None = None,
                 cost_mult: float = 1.0, windows: pd.DataFrame | None = None,
                 splits: tuple[str, ...] | None = None, include_test: bool = False,
                 spy: pd.Series | None = None):
    """Replay the strategy window by window. Returns (trades, equity, metrics).

    pairs_df    rows of selected_pairs.csv for ONE method (window_id, method, etf1, etf2, alpha,
                beta, spread_mean, spread_std, ...). An empty frame gives the cash baseline.
    predictions DataFrame with opp_id and prob (ML strategy only), used with threshold.
    windows     defaults to data/processed/windows.csv.
    splits      e.g. ("train",) or ("val",). Defaults to every split except test.
    include_test must be True to trade test windows (Rule 7: only once, after the freeze).
    spy         SPY close prices for the correlation metric (defaults to close["SPY"]).
    """
    from common.metrics import compute_metrics

    if predictions is not None and threshold is None:
        raise ValueError("Pass a threshold with predictions.")
    windows = load_windows() if windows is None else windows
    if splits is None:
        splits = ("train", "val", "test") if include_test else ("train", "val")
    if "test" in splits and not include_test:
        raise ValueError("Test windows run once, after Lincoln freezes the config (Rule 7). "
                         "Pass include_test=True only for that final run.")
    windows = windows[windows["split"].isin(splits)].sort_values("trading_start")

    probs = None
    if predictions is not None:
        probs = dict(zip(predictions["opp_id"], predictions["prob"]))

    start = float(config["sizing"]["starting_capital"])
    all_trades, curves, next_id, eq = [], [], 1, start
    for win in windows.itertuples():
        pw = pairs_df[pairs_df["window_id"] == win.window_id] if len(pairs_df) else pairs_df
        if len(pw):
            trades, curve, next_id = _run_window(win, pw, close, open_, config, cost_mult,
                                                 probs, threshold, eq, next_id)
        else:  # no pairs: hold cash for the window
            days = close.loc[win.trading_start:win.trading_end].index
            trades, curve = [], pd.Series(eq, index=days, name="equity")
        all_trades += trades
        curves.append(curve.to_frame().assign(window_id=win.window_id, split=win.split))
        eq = float(curve.iloc[-1])

    trades = pd.DataFrame(all_trades, columns=TRADE_COLUMNS)
    equity = pd.concat(curves) if curves else pd.DataFrame(columns=["equity", "window_id", "split"])
    equity.index.name = "date"
    spy = close["SPY"] if spy is None else spy
    metrics = compute_metrics(trades, equity, config, spy=spy)
    metrics.update({"cost_mult": cost_mult, "splits": list(splits),
                    "threshold": threshold, "n_windows": int(len(windows))})
    return trades, equity, metrics
