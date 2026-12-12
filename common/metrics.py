"""Scoreboard numbers for a backtest (team plan, B1 Step 4).

    metrics = compute_metrics(trades, equity, config, spy=close["SPY"])

Sharpe, total and yearly return, max drawdown, win rate, number of trades, average holding
time, correlation with SPY, plus cost and exit-reason breakdowns. Returns are daily changes
in account value; cash earns nothing (risk-free rate taken as 0, stated as a simplification).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def daily_returns(equity: pd.Series, start_value: float) -> pd.Series:
    """Daily % change in account value, with the first day measured against the start value."""
    eq = equity.astype(float)
    prev = eq.shift(1)
    prev.iloc[0] = start_value
    return eq / prev - 1


def sharpe_ratio(returns: pd.Series, periods: int = 252) -> float:
    sd = returns.std(ddof=1)
    if not sd > 1e-12:
        return 0.0
    return float(returns.mean() / sd * np.sqrt(periods))


def max_drawdown(equity: pd.Series, start_value: float) -> float:
    """Biggest fall from a peak, as a negative fraction (-0.10 = -10%)."""
    eq = pd.concat([pd.Series([start_value]), equity.astype(float).reset_index(drop=True)])
    return float((eq / eq.cummax() - 1).min())


def _block(trades: pd.DataFrame, equity: pd.Series, start_value: float, spy: pd.Series | None,
           periods: int) -> dict:
    # If the account ever hits zero, a real broker would have closed it. Daily returns after that
    # point are meaningless (dividing by a negative balance), so risk numbers use the path up to it.
    bust = equity[equity <= 0]
    went_bust = len(bust) > 0
    path = equity.loc[: bust.index[0]] if went_bust else equity
    rets = daily_returns(path, start_value)
    end_value = float(equity.iloc[-1]) if len(equity) else start_value
    n_days = len(equity)
    out = {
        "start_value": start_value,
        "end_value": end_value,
        "total_return": end_value / start_value - 1,
        "annual_return": ((end_value / start_value) ** (periods / n_days) - 1
                          if n_days and end_value > 0 else -1.0),
        "annual_volatility": float(rets.std(ddof=1) * np.sqrt(periods)) if n_days > 1 else 0.0,
        "sharpe": sharpe_ratio(rets, periods) if n_days > 1 else 0.0,
        "went_bust": went_bust,
        "first_bust_date": str(bust.index[0].date()) if went_bust else None,
        "max_drawdown": max_drawdown(equity, start_value) if n_days else 0.0,
        "n_days": n_days,
        "n_trades": int(len(trades)),
        "win_rate": float((trades["net_pnl"] > 0).mean()) if len(trades) else float("nan"),
        "avg_holding_days": float(trades["holding_days"].mean()) if len(trades) else float("nan"),
        "avg_net_pnl_per_trade": float(trades["net_pnl"].mean()) if len(trades) else float("nan"),
        "total_net_pnl": float(trades["net_pnl"].sum()) if len(trades) else 0.0,
        "total_transaction_costs": float(trades["transaction_costs"].sum()) if len(trades) else 0.0,
        "total_borrow_costs": float(trades["borrow_costs"].sum()) if len(trades) else 0.0,
        "exit_reasons": {k: int(v) for k, v in trades["exit_reason"].value_counts().items()} if len(trades) else {},
        "corr_with_spy": float("nan"),
    }
    if spy is not None and n_days > 2 and rets.std() > 1e-12:
        spy_r = spy.pct_change().reindex(path.index)
        both = pd.concat([rets.rename("s"), spy_r.rename("m")], axis=1).dropna()
        if len(both) > 2 and both["m"].std() > 1e-12:
            out["corr_with_spy"] = float(both["s"].corr(both["m"]))
    return out


def compute_metrics(trades: pd.DataFrame, equity: pd.DataFrame, config: dict,
                    spy: pd.Series | None = None) -> dict:
    """Overall metrics plus one block per split found in equity['split']."""
    periods = config["costs"]["trading_days_per_year"]
    start = float(config["sizing"]["starting_capital"])
    eq = equity["equity"] if isinstance(equity, pd.DataFrame) else equity
    metrics = _block(trades, eq, start, spy, periods)
    if isinstance(equity, pd.DataFrame) and "split" in equity and equity["split"].nunique() > 1:
        metrics["by_split"] = {}
        for split, part in equity.groupby("split", sort=False):
            prev = equity.loc[: part.index[0], "equity"]
            start_value = float(prev.iloc[-2]) if len(prev) > 1 else start
            t = trades[trades["split"] == split] if len(trades) else trades
            metrics["by_split"][split] = _block(t, part["equity"], start_value, spy, periods)
    return metrics
