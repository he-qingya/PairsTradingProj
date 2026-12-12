"""Pair screener as of the last data day. Owner: Qingya (Phase V snapshot); integrated into the app by Lincoln.

Same content as analyst2/dashboard.py's screener, reading results/phase5/screener.csv.
"""
import pandas as pd
import streamlit as st

from app.lib import data
from app.lib.ui import page_header

page_header(
    "Pair screener",
    "Qingya (integrated by Lincoln)",
    "The pairs our method selected for the last trading window (W30), and how stretched each gap was on the "
    "last day of our frozen data.",
)

frame = data.phase5_csv("screener")
cfg = data.config()
entry = cfg["signals"]["entry_z"]
st.warning(f"Historical snapshot at {frame.as_of_date.iloc[0]}. Prices are not updated and no new trade can be "
           "placed from this page.")

c1, c2 = st.columns(2)
groups = sorted(frame.group.dropna().unique())
pick = c1.multiselect("ETF group", groups, default=groups)
only = c2.checkbox(f"Only stretched pairs (|z| above {entry:g})")
view = frame[frame.group.isin(pick)]
if only:
    view = view[view.stretched]

prob_name = cfg["label"]["display_name"]
st.dataframe(
    pd.DataFrame({
        "Pair": view.etf1 + " / " + view.etf2,
        "Group": view.group,
        "z-score now": view.zscore.round(2),
        "Stretched?": view.stretched.map({True: "yes", False: "no"}),
        "Half-life (days)": view.half_life.round(1),
        "Last signal": view.last_signal_date.fillna(""),
        prob_name: view.probability_converges.round(2),
    }).sort_values("z-score now", key=abs, ascending=False),
    hide_index=True, width="stretch",
)
st.caption(f"The last column is the model's **{prob_name.lower()}** for the most recent signal, not a "
           "probability of profit. Blank means no scored signal, not zero. Remember the final test found this "
           "score close to a coin flip (ROC-AUC 0.51).")
st.caption("All positions were closed at the end of each trading window. This table shows what the screen "
           "looked like, not orders.")
