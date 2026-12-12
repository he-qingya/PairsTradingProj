"""Correlation heatmap: how alike every pair of ETFs moved in one formation window. Owner: Syahid."""
import pandas as pd
import streamlit as st

from analyst1 import app_figures as fig
from app.lib import data
from app.lib.ui import page_header

page_header(
    "Correlation heatmap",
    "Syahid",
    "Each square shows how closely two ETFs' daily returns moved together during a formation window: "
    "bright red means they moved almost as one, blue means opposite ways. ETFs are sorted by their OPTICS "
    "group, so the red blocks along the diagonal are the groups we search for pairs.",
)

windows = data.windows()


@st.cache_data(show_spinner=False)
def corr_for(window_id: str, clusterer: str) -> pd.DataFrame:
    w = windows[windows.window_id == window_id].iloc[0]
    return fig.correlation_matrix(data.close(), w, data.clusters(), clusterer)


c1, c2 = st.columns([2, 1])
i = c1.selectbox("Window", range(len(windows)),
                 format_func=lambda k: f"{windows.window_id[k]}: formation {windows.formation_start[k]:%b %Y} "
                                       f"to {windows.formation_end[k]:%b %Y}")
clusterer = c2.radio("Sort by groups from", ["optics", "dbscan", "kmeans"],
                     format_func={"optics": "OPTICS (ours)", "dbscan": "DBSCAN", "kmeans": "k-means"}.get,
                     horizontal=True)
corr = corr_for(windows.window_id[i], clusterer)
st.plotly_chart(fig.heatmap_figure(corr), width="stretch")
st.caption("Correlation is not the same as cointegration: two ETFs can move the same way every day and still "
           "drift apart over months. That is why the screen also runs a cointegration test. ETFs in no group "
           "are at the bottom right.")
