"""Final test, the random-filter check, model quality and SHAP. Owner: Lincoln (from Qingya's Phase IV/V files)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.lib import data
from app.lib.ui import num, page_header, pct

page_header(
    "Final test and model (SHAP)",
    "Lincoln, from Qingya's Phase IV and V results",
    "The trade filter was chosen on 2021-2023, then **frozen** and run **once** on 2024 to 4 Dec 2026. "
    "This page shows whether it really helped.",
)

cls = data.phase5_json("classification_metrics")
rnd = data.phase5_json("random_filter_summary")
board = data.scoreboard()
val = board[(board.split == "val") & (board.strategy == "ml_filtered")].iloc[0]
test = board[(board.split == "test") & (board.strategy == "ml_filtered") & (board.cost_mult == 1.0)].iloc[0]

st.subheader("1. Validation looked promising, the test did not")
a, b, c, d = st.columns(4)
a.metric("Validation return (2021-23)", pct(val.total_return), f"{int(val.n_trades)} trades", delta_color="off", delta_arrow="off")
b.metric("Test return (2024-26)", pct(test.total_return), f"{int(test.n_trades)} trades", delta_color="off", delta_arrow="off")
c.metric("Test ROC-AUC", num(cls["roc_auc"], 3), "0.5 = coin flip", delta_color="off", delta_arrow="off")
d.metric("Random filters beating the model", pct(rnd["share_beating_model_return"], 1).lstrip("+"),
         f"of {rnd['repetitions']} runs", delta_color="off", delta_arrow="off")

st.subheader("2. Did the model beat picking trades at random?")
st.markdown(
    f"We gave every test signal a **random** score instead of the model's, kept the same number of trades "
    f"(about {rnd['model_test_trades']}), and replayed the backtest **{rnd['repetitions']} times**. "
    f"If the model had real skill, it should beat most random runs. It beat only "
    f"**{pct(1 - rnd['share_beating_model_return'], 1).lstrip('+')}** of them."
)
tab_test, tab_val = st.tabs(["Test years (2024-26)", "Validation years (2021-23)"])
for tab, folder, model_ret in [
    (tab_test, "phase5", rnd["model_test_return"]),
    (tab_val, "phase4", float(val.total_return)),
]:
    runs = pd.read_csv(data.RESULTS / folder / "random_filter_runs.csv")
    fig = go.Figure(go.Histogram(x=runs.total_return * 100, nbinsx=30, marker_color="#bdc3c7",
                                 name="Random filters"))
    fig.add_vline(x=model_ret * 100, line_color="#2a6fdb", line_width=3,
                  annotation_text=f"Our model: {pct(model_ret)}", annotation_position="top")
    fig.add_vline(x=runs.total_return.mean() * 100, line_color="#7f8c8d", line_dash="dot",
                  annotation_text=f"Random average: {pct(runs.total_return.mean())}",
                  annotation_position="bottom right")
    fig.update_layout(height=320, xaxis_title="Total return of one run (%)", yaxis_title="Number of runs",
                      showlegend=False, margin=dict(t=30))
    tab.plotly_chart(fig, width="stretch")
st.caption("Validation: the model and random filters were roughly tied, so the gain came from trading less, not "
           "from picking better. Test: random filters did better on average. This is a diagnostic, not a formal "
           "significance test.")

st.subheader("3. Final test scoreboard (normal costs)")
t1 = board[(board.split == "test") & (board.cost_mult == 1.0)].copy()
t1["order"] = t1.strategy.map({k: i for i, k in enumerate(data.STRATEGIES)})
t1 = t1.sort_values("order")
st.dataframe(pd.DataFrame({
    "Strategy": t1.strategy.map(data.STRATEGIES),
    "Return": t1.total_return.map(pct),
    "Sharpe": t1.sharpe.map(num),
    "Worst drop": t1.max_drawdown.map(pct),
    "Trades": t1.n_trades.astype(int),
}), hide_index=True, width="stretch")

st.subheader("4. What the model paid attention to (SHAP)")
st.markdown(
    "SHAP splits each prediction into how much each input pushed it up or down. Bigger bars mean the input "
    "mattered more **to the model**. That is not the same as the input causing convergence, and with a test "
    "ROC-AUC of 0.51 the model's patterns did not turn into a trading edge."
)
FEATURE_NAMES = {
    "days_since_window_start": "Days since the trading window started",
    "spread_std": "How wide the spread normally swings",
    "corr_60d": "60-day correlation of the two ETFs",
    "half_life": "Half-life (days for half the gap to close)",
    "spy_return_20d": "S&P 500's last 20-day return",
    "z_change_5d": "Change in z over the last 5 days",
    "corr_stability_60d": "How stable that correlation has been",
    "z": "z-score at the signal",
    "vix": "VIX (market fear gauge)",
    "same_group": "Both ETFs in the same group",
}
shap5 = data.phase5_csv("shap_importance").sort_values("mean_absolute_shap")
fig_s = go.Figure(go.Bar(x=shap5.mean_absolute_shap, y=shap5.feature.map(lambda f: FEATURE_NAMES.get(f, f)),
                         orientation="h", marker_color="#2a6fdb"))
fig_s.update_layout(height=380, xaxis_title="Average size of effect on the model's score (mean |SHAP|)",
                    margin=dict(t=10, l=10))
st.plotly_chart(fig_s, width="stretch")
dist = data.figure_path("results/phase5/shap_distribution.png")
if dist:
    with st.expander("Detailed SHAP chart (each dot is one test signal)"):
        st.image(str(dist), width="stretch")

st.subheader("5. Where it won and lost")
y_col, g_col = st.columns(2)
by_year = data.phase5_csv("ml_filtered_by_year")
y_col.markdown("**ML filter, by calendar year**")
y_col.dataframe(pd.DataFrame({"Year": by_year.year.astype(str), "Return": by_year.total_return.map(pct),
                              "Trades": by_year.executed_trades}), hide_index=True, width="stretch")
by_group = data.phase5_csv("ml_filtered_by_group")
g_col.markdown("**ML filter, by ETF group**")
g_col.dataframe(pd.DataFrame({"Group": by_group.group, "Trades": by_group.executed_trades,
                              "Net P&L (USD)": by_group.net_pnl_usd.round(2),
                              "Win rate": by_group.win_rate.map(lambda x: pct(x, 0).lstrip("+"))}),
                hide_index=True, width="stretch")

st.subheader("6. Limitations we state openly")
st.markdown(
    """
- **One test period** of about three years and only 31 filtered trades: too few to prove or rule out a small edge.
- **Equal-dollar legs**, not beta-weighted, so many hedges are imperfect.
- **100 ETFs that still exist today**: funds that closed are missing (survivorship bias).
- **Costs are estimates.** Real fees, spreads and borrow rates vary.
- The model's label is "probability the spread converges before stop or timeout", **not** probability of profit.
"""
)
st.caption("Full method and numbers: results/phase5/FINAL_TEST_REPORT.md in the repository.")
