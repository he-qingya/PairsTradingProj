"""Home page: what the project is, the honest headline result, and where to look next. Owner: Lincoln."""
import streamlit as st

from app.lib import data
from app.lib.theme import hero
from app.lib.ui import FROZEN_NOTE, pct

hero(
    "NUS Fintech Society · ML/AI capstone",
    "ML-Assisted Statistical ETF Pairs Arbitrage",
    "Some ETFs usually move together, like two oil funds or two bond funds. When the price gap between such a pair "
    "stretches unusually wide, we bet it will close: buy the cheap one, short the expensive one. A machine-learning "
    "<b>trade filter</b> then tries to pick which of those bets are worth taking.",
    ["<b>100</b> US ETFs", "<b>15</b> years of daily prices", "<b>30</b> rolling windows",
     "<b>5</b> strategies, one backtester", "<b>1</b> untouched final test"],
)
st.caption(f"Lincoln You (Tech Lead), Muhammad Syahid, He Qingya. {FROZEN_NOTE}")

board = data.scoreboard()
test1x = board[(board.split == "test") & (board.cost_mult == 1.0)].set_index("strategy")

st.subheader("The honest headline: the final test (2024 to 4 Dec 2026, normal costs)")
cols = st.columns(5)
for col, (key, label) in zip(cols, data.STRATEGIES.items()):
    if key in test1x.index:
        r = test1x.loc[key]
        col.metric(label, pct(r.total_return), f"{int(r.n_trades)} trades", delta_color="off", delta_arrow="off")

st.warning(
    "**No strategy beat cash reliably after costs.** Our ML-filtered strategy lost 1.68% over the test years. "
    "Random filters that took the same number of trades did better on average (-0.80%), and the model's "
    "ability to tell good trades from bad was close to a coin flip (ROC-AUC 0.51). Cointegration-only made "
    "+1.55%, but that flips to -14% once costs double. We ran the test once, kept the result, and report it as is."
)

st.subheader("How the system works")
st.markdown(
    """
| Step | What happens | Where to see it |
|---|---|---|
| 1. Data | 100 US ETFs, daily prices 2011 to 4 Dec 2026, downloaded once and frozen | |
| 2. Rolling windows | Learn on 12 months, trade the next 6, slide forward 6 months (30 windows) | |
| 3. Find look-alikes | PCA turns each ETF's daily moves into a 5-number fingerprint; OPTICS groups similar fingerprints | ETF universe map, Correlation heatmap |
| 4. Screen pairs | Inside each group keep pairs that are cointegrated (p < 0.05), revert in 1 to 60 days, cross their mean 12+ times, and move the same way | Pair explorer |
| 5. Trade rules | Enter when the gap's z-score passes ±2, exit at ±0.5, stop at ±3.5 or after 20 days; next-day open fills; real costs | Pair explorer, Backtest |
| 6. Trade filter | XGBoost scores each signal's chance of converging before a stop or timeout; trade only if the score is at least 0.30 | Final test and model |
| 7. Judge it | Train 2012-2020, tune on 2021-2023, then test once on 2024-2026 against 4 baselines and 200 random filters | Backtest, Final test |
"""
)

st.subheader("What we learned")
st.markdown(
    """
- **Clustering cuts the number of tests** from about 4,800 to about 160 per window, so far fewer pairs pass by luck.
- **Costs decide everything** in pairs trading: small, frequent profits get eaten by fees, which is why the
  near-identical "distance" pairs lose.
- **A validation win is not proof.** The filter looked good on 2021-2023 (+0.70%), but random filters did about as
  well, and on the untouched test years it lost. The final test is the number that counts.
- **Limitations we present openly:** equal-dollar legs (not beta-weighted), a small universe of 100 surviving ETFs,
  few trades per year, and one test period.
"""
)
st.caption("Source code, data and every decision: see the GitHub repository's README and docs/DIARY.md.")
