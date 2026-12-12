"""The app's page list (the sidebar). Start the app from the repo root with

    streamlit run streamlit_app.py

(which runs this file). This file only sets up the page list. Each page lives in its own file under
app/pages/, owned by one person (team plan A4). To add a page, add one line to PAGES below.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # so pages can import common/, app/, analyst1/, analyst2/
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="ETF Pairs Arbitrage (ML-assisted)", page_icon="📈", layout="wide")

from app.lib import theme  # noqa: E402

theme.apply()  # black theme, chart template and animations for every page

PAGES_DIR = Path(__file__).resolve().parent / "pages"

# section -> list of (file, title, icon). Owners: L = Lincoln, S = Syahid, Q = Qingya.
PAGES = {
    "Overview": [
        ("0_overview.py", "Project overview", "🏠"),                     # L
    ],
    "Try it yourself": [
        ("8_pair_lab.py", "Pair lab", "🧰"),                             # L
    ],
    "How we pick pairs": [
        ("1_universe_map.py", "ETF universe map", "🗺️"),                 # S (Phase VI)
        ("2_heatmap.py", "Correlation heatmap", "🟥"),                   # S (Phase VI, optional)
        ("3_pair_explorer.py", "Pair explorer", "🔍"),                   # S (Phase VI)
    ],
    "How the strategy did": [
        ("5_backtest.py", "Backtest vs baselines", "📊"),                # L
        ("7_results.py", "Final test and model (SHAP)", "🧪"),           # L, from Qingya's Phase V files
        ("4_screener.py", "Pair screener (4 Dec 2026)", "📋"),           # Q, integrated by L
    ],
    "Demo only": [
        ("6_news_tracker.py", "News tracker (forward-only demo)", "📰"),  # Q, integrated by L
    ],
}

nav = {
    section: [st.Page(str(PAGES_DIR / f), title=t, icon=i, default=(f == "0_overview.py"))
              for f, t, i in items if (PAGES_DIR / f).exists()]
    for section, items in PAGES.items()
}
st.navigation(nav).run()
