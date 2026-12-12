"""ETF universe map: every ETF placed by its PCA fingerprint and coloured by cluster. Owner: Syahid."""
import pandas as pd
import streamlit as st

from analyst1 import app_figures as fig
from app.lib import data
from app.lib.ui import page_header

page_header(
    "ETF universe map",
    "Syahid",
    "Each dot is one ETF, placed by how its daily returns behaved during a formation window. ETFs that "
    "behave alike land close together, and the clustering step groups them. We only look for pairs inside "
    "a group.",
)

windows = data.windows()
CLUSTERERS = {"optics": "OPTICS (what we use)", "dbscan": "DBSCAN (comparison)", "kmeans": "k-means, k = 10 (comparison)"}


def window_label(w) -> str:
    return (f"{w.window_id}: formation {w.formation_start:%b %Y} to {w.formation_end:%b %Y} "
            f"({data.SPLITS[w.split].split(' (')[0].lower()})")


@st.cache_data(show_spinner=False)
def map_for(window_id: str, clusterer: str) -> pd.DataFrame:
    w = windows[windows.window_id == window_id].iloc[0]
    return fig.pca_map_data(data.close(), w, data.clusters(), data.universe(), clusterer)


c1, c2 = st.columns([2, 1])
i = c1.selectbox("Window", range(len(windows)), format_func=lambda k: window_label(windows.iloc[k]))
clusterer = c2.radio("Clustering method", list(CLUSTERERS), format_func=CLUSTERERS.get)
w = windows.iloc[i]

m = map_for(w.window_id, clusterer)
evr = m.attrs.get("explained_variance", [])
n_clusters = m.loc[m.cluster_id >= 0, "cluster_id"].nunique()
n_noise = int((m.cluster_id < 0).sum())

k = st.columns(4)
k[0].metric("ETFs with a full year", len(m))
k[1].metric("Groups found", n_clusters)
k[2].metric("ETFs in no group (grey)", n_noise)
if evr:
    k[3].metric(f"Movement explained by {len(evr)} themes", f"{sum(evr):.0%}")

st.plotly_chart(fig.universe_map_figure(m), width="stretch")
if len(evr) >= 2:
    st.caption(f"The map shows the first two of {len(evr)} themes (they explain {evr[0]:.0%} and {evr[1]:.0%} "
               f"of daily movement). Clustering used all {len(evr)}, so two dots can look close here but sit "
               "in different groups. Most stock funds crowd into one corner because theme 1 (the whole market) "
               "moves them all alike: drag a box over that corner to zoom in, double-click to zoom out.")

st.markdown(
    """
**How this works, in plain English.**
*PCA* looks at a year of daily returns for every ETF and finds a handful of hidden "themes" that drive many of
them at once: theme 1 is roughly "the whole stock market", and later themes pick up things like interest rates
or oil. Each ETF gets a fingerprint: how strongly it follows each theme. *OPTICS* then groups ETFs whose
fingerprints are tightly packed together, without being told how many groups to find. ETFs that fit no group
are shown as **grey dots**: they are never paired.
"""
)
ts = data.tests_summary().set_index(["window_id", "method"])
if (w.window_id, "ml") in ts.index and (w.window_id, "coint") in ts.index:
    ml, co = ts.loc[(w.window_id, "ml")], ts.loc[(w.window_id, "coint")]
    st.markdown(
        f"**Why bother grouping?** In {w.window_id}, testing every possible pair would mean "
        f"{int(co.n_coint_tests):,} cointegration tests, and about {co.expected_false_passes_at_5pct:.0f} would "
        f"pass by luck alone at a 5% bar. Testing only inside OPTICS groups means {int(ml.n_coint_tests):,} tests "
        f"(about {ml.expected_false_passes_at_5pct:.0f} lucky passes), and {int(ml.n_selected)} pairs were kept."
    )

st.subheader("The groups in this window")
table = fig.cluster_table(m, data.selected_pairs(), w.window_id)
table["cluster_id"] = table.cluster_id.map(lambda c: "No group" if c < 0 else str(c))
label = "ML pairs chosen" if clusterer == "optics" else "ML pairs (from OPTICS) inside this group"
st.dataframe(
    table.rename(columns={"cluster_id": "Group", "n_etfs": "ETFs", "etfs": "Members", "ml_pairs": label}),
    hide_index=True, width="stretch",
)
if clusterer != "optics":
    st.caption("Our pairs were picked with OPTICS. This count shows how many of those pairs would still sit "
               "inside one group under this method.")
