"""Point-in-time Phase IV opportunities from the frozen training/validation data.

No test window is accepted here. The shared spread and lifecycle functions define
both the signal and the label, including window-end exits.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from common.backtester import first_exit, make_opp_id, signal_days
from common.spread import SpreadFit, pair_zscore


FEATURES = (
    "z", "z_change_5d", "half_life", "spread_std", "corr_60d",
    "corr_stability_60d", "days_since_window_start", "same_group",
    "vix", "spy_return_20d",
)


def feature_settings() -> dict:
    return json.loads(Path(__file__).with_name("feature_config.json").read_text(encoding="utf-8"))


def _fit(row) -> SpreadFit:
    return SpreadFit(float(row.alpha), float(row.beta), float(row.spread_mean),
                     float(row.spread_std), 0)


def build_opportunities(pairs: pd.DataFrame, close: pd.DataFrame, vix: pd.DataFrame,
                        windows: pd.DataFrame, cfg: dict,
                        include_test: bool = False) -> pd.DataFrame:
    """List every eligible 2-sigma excursion, before portfolio-capacity filtering.

    Formation prices are read only to compute historical features. Pair statistics
    stay frozen from the supplied formation fit. No prices later than the last
    allowed window are used, even if a caller passes a longer price frame.
    Phase V may opt in to the sealed test windows after the config freeze.
    """
    splits = ("test",) if include_test else ("train", "val")
    allowed = windows.loc[windows["split"].isin(splits)].copy()
    if allowed.empty:
        raise ValueError("No training or validation windows")
    if not include_test and (pairs["window_id"].isin(windows.loc[windows["split"] == "test", "window_id"])).any():
        raise ValueError("Test-window pairs supplied to Phase IV")
    last_allowed = allowed["trading_end"].max()
    close = close.loc[:last_allowed]
    settings = feature_settings()
    spy_return = close["SPY"].pct_change(settings["spy_return_sessions"], fill_method=None)
    vix_close = vix.set_index("date")["vix_close"].sort_index().reindex(close.index)
    rows: list[dict] = []

    for win in allowed.sort_values("trading_start").itertuples():
        days = close.loc[win.trading_start:win.trading_end].index
        if len(days) < 2:
            continue
        history = close.loc[win.formation_start:win.trading_end]
        selected = pairs.loc[pairs["window_id"] == win.window_id]
        for pair in selected.itertuples(index=False):
            p1, p2 = history[pair.etf1], history[pair.etf2]
            z = pair_zscore(p1, p2, _fit(pair))
            signals = signal_days(z, cfg["signals"]["entry_z"]).reindex(days, fill_value=False)
            signal_positions = np.flatnonzero(signals.iloc[:-1].to_numpy())
            if not len(signal_positions):
                continue
            ret1, ret2 = p1.pct_change(fill_method=None), p2.pct_change(fill_method=None)
            corr = ret1.rolling(settings["correlation_sessions"]).corr(ret2)
            short_corr = ret1.rolling(settings["correlation_stability_short_sessions"]).corr(ret2)
            stability = short_corr.rolling(settings["correlation_stability_sessions"]).std()
            z_trading = z.reindex(days)
            for pos in signal_positions:
                date = days[pos]
                exit_pos, reason = first_exit(z_trading, int(pos), cfg)
                # The backtester force-closes at the final close before inspecting
                # that day's convergence/stop signal.
                if exit_pos == len(days) - 1:
                    reason = "window_end"
                exit_date = days[-1] if reason == "window_end" else days[exit_pos + 1]
                rows.append({
                    "opp_id": make_opp_id(win.window_id, pair.method, pair.etf1, pair.etf2, date),
                    "window_id": win.window_id, "split": win.split, "method": pair.method,
                    "etf1": pair.etf1, "etf2": pair.etf2, "signal_date": date,
                    "direction": -1 if z.loc[date] > 0 else 1,
                    "z": float(z.loc[date]),
                    "z_change_5d": float(z.loc[date] - z.iloc[z.index.get_loc(date) - settings["z_change_sessions"]]),
                    "half_life": float(pair.half_life), "spread_std": float(pair.spread_std),
                    "corr_60d": float(corr.loc[date]),
                    "corr_stability_60d": float(stability.loc[date]),
                    "days_since_window_start": int(pos), "same_group": int(pair.same_group),
                    "vix": float(vix_close.loc[date]), "spy_return_20d": float(spy_return.loc[date]),
                    "label": int(reason == "converge"), "exit_date": exit_date,
                    "exit_reason": reason,
                })
    return pd.DataFrame(rows, columns=[
        "opp_id", "window_id", "split", "method", "etf1", "etf2", "signal_date",
        "direction", *FEATURES, "label", "exit_date", "exit_reason",
    ])
