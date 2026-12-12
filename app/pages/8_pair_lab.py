"""Pair lab: test any pair of our ETFs on any dates with the project's rules. Owner: Lincoln.

A tool, not a result: nothing here changes the frozen results, and nothing is saved.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from app.lib import data
from app.lib import pair_lab as lab
from app.lib.ui import num, page_header, pct

page_header(
    "Pair lab",
    "Lincoln",
    "Test **your own** pair. Pick two of our 100 ETFs and a 12-month learning period. The lab runs the same "
    "4-rule screen our method uses, draws the gap's z-score, then trades the next months with our exact rules "
    "and costs. Or let it search a whole group of ETFs for pairs that pass.",
)
st.caption("A learning tool on historical prices up to 4 Dec 2026. Results here are not part of our tested "
           "strategy, are not saved, and are not advice. Searching many pairs and dates will always turn up "
           "some that look great by luck.")

cfg = data.config()
close, uni = data.close(), data.universe()
tickers = sorted(uni.ticker)
groups = dict(zip(uni.ticker, uni.group))
last_day = close.index.max().date()
first_day = close.index.min().date()


@st.cache_data(show_spinner="Screening the pair...", max_entries=128)
def screen(a, b, f0, f1):
    return lab.screen_pair(data.close(), a, b, f0, f1, data.config())


@st.cache_data(show_spinner="Trading it with our rules...", max_entries=128)
def backtest(pair, f0, f1, t0, t1, cost):
    return lab.lab_backtest(data.close(), data.open_(), pair, (f0, f1), (t0, t1), data.config(), cost)


@st.cache_data(show_spinner="Testing every pair in the group (a few seconds)...", max_entries=32)
def search(group, f0, f1):
    names = uni[uni.group == group].ticker.tolist()
    return lab.screen_group(data.close(), names, f0, f1, data.config())


tab_test, tab_find = st.tabs(["Test a pair", "Find pairs in a group"])

# ---------------- Tab 2: find pairs (defined first so its pick can prefill tab 1) ----------------
with tab_find:
    st.markdown("Pick a group and a 12-month learning period. The lab tests every pair in the group with our "
                "4 rules, the same way our method screens each cluster.")
    c1, c2 = st.columns(2)
    group = c1.selectbox("ETF group", sorted(uni.group.unique()), index=sorted(uni.group.unique()).index("sector"))
    f_end_find = c2.date_input("Learning period ends", value=pd.Timestamp("2021-12-31").date(),
                               min_value=pd.Timestamp("2012-01-31").date(), max_value=last_day, key="find_end")
    f_start_find = (pd.Timestamp(f_end_find) - pd.DateOffset(years=1) + pd.Timedelta(days=1)).date()
    n = int((uni.group == group).sum())
    st.caption(f"{n} ETFs → {n * (n - 1) // 2} pairs to test, learning on {f_start_find} to {f_end_find}.")
    if st.button("Search the group"):
        found = search(group, f_start_find, f_end_find)
        passed = found[found.passes]
        st.success(f"{len(passed)} of {len(found)} pairs pass all 4 rules. At a 5% bar, about "
                   f"{0.05 * len(found):.0f} would pass by luck alone: the multiple-testing problem our "
                   "clustering step is there to shrink.")
        st.dataframe(pd.DataFrame({
            "Pair": passed.etf1 + " / " + passed.etf2,
            "Cointegration p-value": passed.coint_pvalue.round(4),
            "Half-life (days)": passed.half_life.round(1),
            "Mean crossings": passed.n_crossings,
            "Beta": passed.beta.round(2),
        }), hide_index=True, width="stretch")
        st.caption("Copy a pair into the 'Test a pair' tab to see its chart and trades.")

# ---------------- Tab 1: test a pair ----------------
with tab_test:
    c1, c2, c3 = st.columns(3)
    etf1 = c1.selectbox("First ETF", tickers, index=tickers.index("EEM"),
                        format_func=lambda t: f"{t} ({groups[t]})")
    etf2 = c2.selectbox("Second ETF", tickers, index=tickers.index("FXI"),
                        format_func=lambda t: f"{t} ({groups[t]})")
    f_end = c3.date_input("Learning period ends", value=pd.Timestamp("2021-12-31").date(),
                          min_value=pd.Timestamp("2012-01-31").date(),
                          max_value=(pd.Timestamp(last_day) - pd.DateOffset(months=1)).date())
    c4, c5 = st.columns(2)
    months = c4.select_slider("Then trade for", options=[3, 6, 9, 12], value=6, format_func=lambda m: f"{m} months")
    cost = c5.select_slider("Trading costs", options=[0.0, 1.0, 2.0, 4.0], value=1.0,
                            format_func=lambda m: "none" if m == 0 else ("normal" if m == 1 else f"{m:g}x"))

    f_start = (pd.Timestamp(f_end) - pd.DateOffset(years=1) + pd.Timedelta(days=1)).date()
    t_start = (pd.Timestamp(f_end) + pd.Timedelta(days=1)).date()
    t_end = min((pd.Timestamp(t_start) + pd.DateOffset(months=months) - pd.Timedelta(days=1)).date(), last_day)

    if etf1 == etf2:
        st.warning("Pick two different ETFs.")
        st.stop()
    a, b = sorted([etf1, etf2])  # same orientation as the project: alphabetical
    try:
        pair = screen(a, b, f_start, f_end)
    except ValueError as err:
        st.error(str(err))
        st.stop()

    st.markdown(f"**Learning period:** {f_start} to {f_end} · **Trading period:** {t_start} to {t_end}")
    st.subheader(f"1. Does {a} / {b} pass our screen?")
    left, right = st.columns([2, 3])
    for rule, ok in pair["checks"].items():
        left.markdown(f"{'✅' if ok else '❌'} {rule}")
    if pair["passes"]:
        left.success("Passes all 4 rules: our method would consider trading it (if clustering grouped them).")
    else:
        left.warning("Fails at least one rule: our method would not trade it. You can still see what would have "
                     "happened below.")
    right.markdown(
        f"""
| Measure | Value | In plain words |
|---|---|---|
| Cointegration p-value | {num(pair['coint_pvalue'], 4)} | Chance a gap this tidy appears by luck; we need below {cfg['pair_screening']['coint_pvalue_max']:g} |
| Hedge ratio (beta) | {num(pair['beta'], 3)} | {a} tends to move about {abs(pair['beta']):.2f}% {'with' if pair['beta'] > 0 else 'against'} each 1% move in {b} |
| Half-life | {num(pair['half_life'], 1)} days | After stretching, half the gap closes in about this many trading days |
| Mean crossings | {pair['n_crossings']} | How often the gap swung back through its average in the learning year |
"""
    )

    st.subheader("2. The gap over time")
    series = lab.lab_series(close, pair, f_start, t_end)
    trades, equity, metrics = backtest(pair, f_start, f_end, t_start, t_end, cost)
    sig = cfg["signals"]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.45, 0.55], vertical_spacing=0.06,
                        subplot_titles=("Prices (both start at 100)", "Gap z-score"))
    fig.add_trace(go.Scatter(x=series.index, y=series.price1_norm, name=a, line=dict(color="#4f8cff")), 1, 1)
    fig.add_trace(go.Scatter(x=series.index, y=series.price2_norm, name=b, line=dict(color="#ff9f5a")), 1, 1)
    fig.add_trace(go.Scatter(x=series.index, y=series.z, name="z-score", line=dict(color="#e6e8ee", width=1.4)), 2, 1)
    for level, label, colour in [(sig["entry_z"], "enter", "#3ddc97"), (sig["exit_z"], "take profit", "#8b95a7"),
                                 (sig["stop_z"], "stop", "#ff6b6b")]:
        for s in (1, -1):
            fig.add_hline(y=s * level, line_dash="dot", line_color=colour, row=2, col=1,
                          annotation_text=label if s == 1 else None, annotation_position="right")
    for r in (1, 2):
        fig.add_vrect(x0=f_start, x1=f_end, fillcolor="#ffffff", opacity=0.05, line_width=0, row=r, col=1)
    if len(trades):
        fig.add_trace(go.Scatter(x=trades.entry_date, y=series.z.reindex(trades.entry_date), mode="markers",
                                 name="entry", marker=dict(symbol="triangle-up", size=11, color="#3ddc97")), 2, 1)
        fig.add_trace(go.Scatter(x=trades.exit_date, y=series.z.reindex(trades.exit_date), mode="markers",
                                 name="exit", marker=dict(symbol="x", size=10, color="#ff6b6b"),
                                 text=trades.exit_reason + ", $" + trades.net_pnl.round(2).astype(str),
                                 hovertemplate="%{text}<extra></extra>"), 2, 1)
    fig.update_layout(height=560, hovermode="x unified", legend=dict(orientation="h", y=-0.08), margin=dict(t=40))
    st.plotly_chart(fig, width="stretch")
    st.caption("Grey band = learning period (the fit and the 'normal' gap come only from here). After it, no "
               "future prices are used to judge the gap.")

    st.subheader("3. What our rules would have done")
    if trades.empty:
        st.info(f"No trades: the gap never stretched past ±{sig['entry_z']:g} in the trading period.")
    else:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Net profit (USD)", f"{trades.net_pnl.sum():+.2f}")
        k2.metric("Trades", len(trades))
        k3.metric("Won after costs", f"{(trades.net_pnl > 0).sum()} of {len(trades)}")
        k4.metric("Fees + borrow (USD)", f"{(trades.transaction_costs + trades.borrow_costs).sum():.2f}")
        st.dataframe(pd.DataFrame({
            "Entry": trades.entry_date.dt.date, "Exit": trades.exit_date.dt.date,
            "Position": trades.direction.map({1: f"long {a} / short {b}", -1: f"short {a} / long {b}"}),
            "Why it closed": trades.exit_reason.map({"converge": "gap closed", "stop": "stop-loss",
                                                     "timeout": "20-day limit", "window_end": "period ended"}),
            "Days held": trades.holding_days,
            "Net P&L (USD)": trades.net_pnl.round(2),
        }), hide_index=True, width="stretch")
        st.caption(f"Each trade is ${cfg['sizing']['leg_notional']:,} long and ${cfg['sizing']['leg_notional']:,} short, "
                   f"signal at the close and filled at the next open. Return on the $10,000 account: "
                   f"{pct(metrics['total_return'])}.")
        st.caption("Why can 'gap closed' lose and 'stop-loss' win? Both legs are the same dollar size, but the "
                   f"hedge ratio here is {pair['beta']:.2f}, not 1. So the profit also depends on how the two ETFs "
                   "moved overall, not only on the gap. That imperfect hedge is a known limitation of our "
                   "equal-dollar rule.")
