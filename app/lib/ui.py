"""Small shared building blocks so every page looks and reads the same."""
from __future__ import annotations

import math

import streamlit as st

# One colour per strategy, used on every chart so the audience learns them once.
STRATEGY_COLOURS = {
    "ml_filtered": "#2a6fdb",   # our strategy: the strong blue
    "ml_nofilter": "#8fb3ee",   # same pairs, no filter: light blue
    "coint": "#e07b39",         # cointegration only: orange
    "distance": "#9b59b6",      # distance: purple
    "cash": "#7f8c8d",          # cash: grey
}

FROZEN_NOTE = ("All numbers come from saved files built on prices frozen at 4 Dec 2026. "
               "Nothing on this site is live, and none of it is investment advice.")


def page_header(title: str, owner: str, intro: str) -> None:
    """Title, who built the page, and one plain-English line on what it shows."""
    st.title(title)
    st.caption(f"Built by {owner}. {FROZEN_NOTE}")
    if intro:
        st.markdown(intro)


def placeholder(title: str, owner: str, what: str, reads: list[str]) -> None:
    """A tidy 'coming soon' page for a page another teammate is building."""
    st.title(title)
    st.info(f"**Coming soon.** {owner} is building this page (Phase VI).")
    st.markdown(f"**What it will show:** {what}")
    st.markdown("**Saved files it will read:**\n" + "\n".join(f"- `{r}`" for r in reads))
    st.caption("Spec: handoff/PHASE_6_SPEC.md in the GitHub repo.")


def pct(x, digits: int = 2) -> str:
    """0.0155 -> '+1.55%'. Blank for missing values."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x * 100:+.{digits}f}%"


def num(x, digits: int = 2) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.{digits}f}"
