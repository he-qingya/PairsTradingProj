"""Backtest vs baselines, plus a what-if explorer. Owner: Lincoln.

Part 1 shows SAVED results only. Part 2 (what-if) reruns the shared backtester in memory on the
train or validation years; it never touches the test years and never writes a file.
"""
import copy

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.lib import data
from app.lib.ui import STRATEGY_COLOURS, num, page_header, pct

page_header(
    "Backtest vs baselines",
    "Lincoln",
    "Every strategy replayed through the **same backtester** with the same rules and costs: $10,000 account, "
    "10 slots of $1,000 a side, next-day-open fills, 0.05% fees per trade leg and a 1% a year borrow fee on shorts.",
)

# ---------------- Part 1: saved results ----------------
c1, c2 = st.columns(2)
split = c1.radio("Period", list(data.SPLITS), index=2, format_func=data.SPLITS.get, horizontal=True)
cost = c2.radio("Trading costs", [1, 2, 4], format_func=lambda m: "normal" if m == 1 else f"{m}x normal",
                horizontal=True)

fig = go.Figure()
for key, label in data.STRATEGIES.items():
    eq = data.equity(key, split, cost)
    if eq is None:
        continue
    fig.add_trace(go.Scatter(x=eq.index, y=eq["equity"], name=label, mode="lines",
                             line=dict(color=STRATEGY_COLOURS[key], width=3 if key == "ml_filtered" else 1.6)))
fig.update_layout(height=430, yaxis_title="Account value (USD)", hovermode="x unified",
                  legend=dict(orientation="h", y=-0.15), margin=dict(t=20))
st.plotly_chart(fig, width="stretch")

if split == "train" or (split == "val" and cost != 1):
    st.caption("The ML-filter line is missing here because the filter was trained on these years (train) or "
               "only saved at normal cost (validation). It exists for validation at normal cost and for the test.")

board = data.scoreboard()
view = board[(board.split == split) & (board.cost_mult == float(cost))].copy()
view = view.merge(data.t_stats()[["strategy", "split", "cost_mult", "t_newey_west", "p_newey_west"]],
                  on=["strategy", "split", "cost_mult"], how="left")
view["order"] = view.strategy.map({k: i for i, k in enumerate(data.STRATEGIES)})
view = view.sort_values("order")
table = pd.DataFrame({
    "Strategy": view.strategy.map(data.STRATEGIES),
    "Total return": view.total_return.map(pct),
    "Per year": view.annual_return.map(pct),
    "Sharpe": view.sharpe.map(num),
    "Worst drop": view.max_drawdown.map(pct),
    "Trades": view.n_trades.astype(int),
    "Win rate": view.win_rate.map(lambda x: pct(x, 0).lstrip("+")),
    "t-stat": view.t_newey_west.map(num),
    "p-value": view.p_newey_west.map(lambda x: num(x, 3)),
})
st.dataframe(table, hide_index=True, width="stretch")
with st.expander("What these columns mean"):
    st.markdown(
        """
- **Total return**: how much the $10,000 account grew or shrank over the whole period, after all costs.
- **Sharpe**: return per unit of wobble, per year. Above 1 is good; around 0 means no reward for the risk.
- **Worst drop** (max drawdown): the biggest fall from a high point to a later low.
- **Win rate**: share of trades that made money after costs.
- **t-stat and p-value**: is the average daily return really different from zero, or could it be luck?
  A t-stat beyond about ±2 (p-value under 0.05) would be convincing. We use the Newey-West version, which allows
  for neighbouring days being linked (one trade lasts up to 20 days). Over a period of Y years,
  t-stat ≈ Sharpe × √Y, so a Sharpe of 0.5 over 3 years is only t ≈ 0.9.
"""
    )

st.info("**Is any result more than luck?** No strategy's average daily return is significantly **above** zero in "
        "any period (every positive t-stat is below 1). The only significant results are losses: distance loses "
        "reliably in every period because its near-twin pairs can't cover their fees.")

st.subheader("Do costs kill it? Return at normal, 2x and 4x costs")
stress = board[board.split == split]
fig2 = go.Figure()
for key, label in data.STRATEGIES.items():
    s = stress[stress.strategy == key].sort_values("cost_mult")
    if s.empty:
        continue
    fig2.add_trace(go.Bar(x=[f"{int(m)}x" for m in s.cost_mult], y=s.total_return * 100, name=label,
                          marker_color=STRATEGY_COLOURS[key]))
fig2.update_layout(barmode="group", height=340, yaxis_title="Total return (%)", margin=dict(t=20),
                   legend=dict(orientation="h", y=-0.2))
st.plotly_chart(fig2, width="stretch")
st.caption("Pairs trading earns many small gaps, so fees matter a lot. Cointegration-only made +1.55% in the test "
           "at normal cost but lost 14% at 2x: its edge was thinner than its fee bill.")

# ---------------- Part 2: what-if ----------------
st.divider()
st.subheader("What if we had picked different rules? (exploration only)")
st.markdown(
    "Move the sliders and the shared backtester replays the **training or validation** years with your rules. "
    "This is for learning only: nothing is saved, the test years are locked, and the frozen results above never "
    "change. It also shows why we froze the rules before the final test: try enough settings and one will look "
    "good by luck."
)
cfg0 = data.config()
sig = cfg0["signals"]
with st.form("whatif"):
    a, b, c = st.columns(3)
    method = a.selectbox("Pairs", ["ml", "coint", "distance"],
                         format_func={"ml": "ML pairs (PCA + OPTICS), no filter", "coint": "Cointegration only",
                                      "distance": "Distance"}.get)
    wsplit = b.selectbox("Years", ["val", "train"], format_func=data.SPLITS.get)
    wcost = c.select_slider("Costs", options=[0.0, 0.5, 1.0, 2.0, 4.0], value=1.0,
                            format_func=lambda m: f"{m:g}x")
    d, e, f, g = st.columns(4)
    entry = d.slider("Enter when |z| passes", 1.0, 3.0, float(sig["entry_z"]), 0.25)
    exit_ = e.slider("Take profit when |z| is back under", 0.0, 1.5, float(sig["exit_z"]), 0.25)
    stop = f.slider("Stop loss when |z| reaches", 2.5, 6.0, float(sig["stop_z"]), 0.25)
    hold = g.slider("Give up after (trading days)", 5, 60, int(sig["max_hold_days"]), 5)
    go_btn = st.form_submit_button("Run what-if")


@st.cache_data(show_spinner="Replaying the backtest...", max_entries=64)
def what_if(method, wsplit, wcost, entry, exit_, stop, hold):
    from common.backtester import run_backtest  # imported here so the saved-results part loads fast

    cfg = copy.deepcopy(data.config())
    cfg["signals"].update(entry_z=entry, exit_z=exit_, stop_z=stop, max_hold_days=hold)
    cfg["limits"]["reentry_requires_reset_inside_z"] = entry
    cfg["label"].update(converge_z=exit_, stop_z=stop, horizon_days=hold)
    pairs = data.selected_pairs()
    _, eq, m = run_backtest(pairs[pairs.method == method], data.close(), data.open_(), cfg,
                            cost_mult=wcost, splits=(wsplit,))
    return eq["equity"], m


if go_btn:
    if exit_ >= entry or stop <= entry:
        st.error("Rules must satisfy: take-profit level < entry level < stop level.")
    else:
        eq_new, m_new = what_if(method, wsplit, wcost, entry, exit_, stop, hold)
        base = data.equity({"ml": "ml_nofilter"}.get(method, method), wsplit, 1)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total return", pct(m_new["total_return"]))
        k2.metric("Sharpe", num(m_new["sharpe"]))
        k3.metric("Worst drop", pct(m_new["max_drawdown"]))
        k4.metric("Trades", int(m_new["n_trades"]))
        fig3 = go.Figure()
        if base is not None:
            fig3.add_trace(go.Scatter(x=base.index, y=base["equity"], name="Frozen rules, normal costs",
                                      line=dict(color="#8b95a7", dash="dot")))
        fig3.add_trace(go.Scatter(x=eq_new.index, y=eq_new.values, name="Your rules",
                                  line=dict(color="#4f8cff", width=2.5)))
        fig3.update_layout(height=360, yaxis_title="Account value (USD)", hovermode="x unified",
                           legend=dict(orientation="h", y=-0.2), margin=dict(t=20))
        st.plotly_chart(fig3, width="stretch")
        st.caption("Exploration on past years only. A better number here is not evidence: it was found by "
                   "searching on the same data it is scored on.")
