"""Pair explorer: one selected pair, its saved statistics, its z-score and every trade made on it. Owner: Syahid."""
import pandas as pd
import streamlit as st

from analyst1 import app_figures as fig
from app.lib import data
from app.lib.ui import page_header

page_header(
    "Pair explorer",
    "Syahid",
    "Pick a window and one of the pairs chosen for it. You'll see both prices, how unusual the gap between "
    "them was each day (the z-score), the pair's statistics in plain words, and every trade the backtester "
    "actually made on it.",
)

cfg = data.config()
sig = cfg["signals"]
sizing = cfg["sizing"]
windows = data.windows()
pairs = data.selected_pairs()

METHODS = {"ml": "ML pairs (PCA + OPTICS + screen)", "coint": "Cointegration only (no clustering)",
           "distance": "Distance (textbook, top 20)"}
# Which saved runs hold the trades for each method and split (see app/lib/data.py).
TRADE_RUNS = {"ml": ["ml_nofilter", "ml_filtered"], "coint": ["coint"], "distance": ["distance"]}
RUN_LABELS = {"ml_nofilter": "ML pairs, no filter (every signal, if a slot was free)",
              "ml_filtered": "ML pairs + trade filter (only signals the model let through)",
              "coint": "Cointegration only", "distance": "Distance (textbook)"}


def window_label(w) -> str:
    return f"{w.window_id}: trades {w.trading_start:%b %Y} to {w.trading_end:%b %Y}"


@st.cache_data(show_spinner=False)
def series_for(window_id: str, method: str, etf1: str, etf2: str) -> pd.DataFrame:
    w = windows[windows.window_id == window_id].iloc[0]
    p = pairs[(pairs.window_id == window_id) & (pairs.method == method)
              & (pairs.etf1 == etf1) & (pairs.etf2 == etf2)].iloc[0]
    return fig.pair_series(data.close(), p, w)


# ---------------------------------------------------------------- choices
c1, c2, c3 = st.columns([1, 2, 1.4])
split = c1.selectbox("Period", list(data.SPLITS), format_func=data.SPLITS.get, index=1)
in_split = windows[windows.split == split].reset_index(drop=True)
w = in_split.iloc[c2.selectbox("Window", range(len(in_split)), format_func=lambda i: window_label(in_split.iloc[i]))]
method = c3.selectbox("Pair-picking method", list(METHODS), format_func=METHODS.get)

runs = {r: data.trades(r, split) for r in TRADE_RUNS[method]}
runs = {r: t for r, t in runs.items() if t is not None}

wp = pairs[(pairs.window_id == w.window_id) & (pairs.method == method)].reset_index(drop=True)
if wp.empty:
    st.info("No pairs passed the screen for this window and method, so there is nothing to explore. "
            "Try another window.")
    st.stop()

# Put the pairs that actually traded first, busiest first, so the default pick has something to show.
first_run = next(iter(runs.values()), None)
n_trades = [len(fig.pair_trades(first_run, w.window_id, a, b)) for a, b in zip(wp.etf1, wp.etf2)]
wp = wp.assign(n_trades=n_trades).sort_values(["n_trades", "coint_pvalue"], ascending=[False, True])
wp = wp.reset_index(drop=True)
i = st.selectbox(
    f"Pair ({len(wp)} chosen for {w.window_id})", range(len(wp)),
    format_func=lambda k: f"{wp.etf1[k]} / {wp.etf2[k]}  ({wp.n_trades[k]} trade{'s' if wp.n_trades[k] != 1 else ''})",
)
p = wp.iloc[i]
st.caption(f"Pairs for {w.window_id} were chosen using only prices from {w.formation_start:%d %b %Y} to "
           f"{w.formation_end:%d %b %Y} (the formation window), then traded from {w.trading_start:%d %b %Y} "
           f"to {w.trading_end:%d %b %Y}.")

# ---------------------------------------------------------------- statistics
st.subheader(f"{p.etf1} / {p.etf2}")
m = st.columns(5)
m[0].metric("Hedge ratio (beta)", f"{p.beta:.2f}")
m[1].metric("Half-life", f"{p.half_life:.1f} days")
m[2].metric("Cointegration p-value", f"{p.coint_pvalue:.3f}")
m[3].metric("Mean crossings", int(p.n_crossings))
m[4].metric("Same ETF group", "Yes" if bool(p.same_group) else "No")
with st.expander("What these numbers mean for this pair", expanded=True):
    st.markdown("\n".join(f"- {line}" for line in fig.describe_pair(p)))

# ---------------------------------------------------------------- chart
series = series_for(w.window_id, method, p.etf1, p.etf2)
pair_runs = {r: fig.pair_trades(t, w.window_id, p.etf1, p.etf2) for r, t in runs.items()}
marker_run = None
if pair_runs:
    marker_run = st.radio("Trade markers on the chart", list(pair_runs), format_func=RUN_LABELS.get,
                          horizontal=True)
st.plotly_chart(fig.pair_explorer_figure(series, pair_runs.get(marker_run), cfg), width="stretch")
st.caption("z-scores use the mean and spread fixed from the 12-month formation window; no future prices are used.")
st.markdown(
    f"**Reading the chart.** When z goes past ±{sig['entry_z']:g} the gap is unusually wide, so the strategy bets on "
    f"it closing (triangle, drawn on the signal day; the trade fills at the next morning's open). It exits "
    f"(cross, also drawn on the signal day) at the next open after the first of: |z| back to "
    f"{sig['exit_z']:g} or less (converged, green), |z| reaching {sig['stop_z']:g} (stop-loss, red), or "
    f"{sig['max_hold_days']} trading days held (timeout, grey). Not every signal becomes a trade: there are only "
    f"{sizing['n_slots']} slots, and a pair must come back inside ±{sig['entry_z']:g} before it can be traded again."
)

# ---------------------------------------------------------------- trades
st.subheader("Trades on this pair (saved backtests, normal costs)")
if not pair_runs:
    st.info("No saved backtest exists for this method and period.")
for r, t in pair_runs.items():
    st.markdown(f"**{RUN_LABELS[r]}**")
    if t.empty:
        st.caption("No trades on this pair in this window.")
        continue
    table = fig.trade_table(t, p.etf1, p.etf2)
    if r == "ml_filtered" and "prob" in t and t.prob.notna().any():
        table["Probability the spread converges before stop or timeout"] = t.prob.round(2).to_numpy()
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption(f"{len(t)} trade{'s' if len(t) != 1 else ''}, net P&L ${t.net_pnl.sum():+.2f} after costs "
               f"(each leg is ${sizing['leg_notional']:,}).")
if method == "ml" and split == "train":
    st.caption("The trade filter has no saved run on the training years (it was trained there), "
               "so only the unfiltered trades are shown.")
