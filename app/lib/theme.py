"""The app's look: a black, professional dark theme with subtle motion.

Colours and fonts are set in .streamlit/config.toml. This file adds what config can't:
CSS polish (cards, glow, entrance animations) and a dark Plotly template so every chart,
including teammates' pages, matches. Called once from app/Home.py before any page runs.
Animations switch off for visitors whose system asks for reduced motion.
"""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ACCENT = "#4f8cff"
ACCENT_2 = "#8b5cf6"
ACCENT_3 = "#22d3ee"
GRID = "#1b2130"
TEXT = "#e6e8ee"
MUTED = "#8b95a7"


def _plotly_template() -> go.layout.Template:
    t = go.layout.Template(pio.templates["plotly_dark"])
    t.layout.update(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=TEXT, size=13),
        colorway=["#4f8cff", "#9cc1ff", "#ff9f5a", "#b48cff", "#8b95a7", "#3ddc97", "#ff6b6b", "#ffd166"],
        xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID),
        yaxis=dict(gridcolor=GRID, zerolinecolor="#2a3245", linecolor=GRID),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=MUTED)),
        hoverlabel=dict(bgcolor="#0e1117", bordercolor="#2a3245", font=dict(color=TEXT)),
        title=dict(font=dict(color=TEXT)),
    )
    return t


CSS = f"""
<style>
:root {{
  --accent: {ACCENT}; --accent2: {ACCENT_2}; --accent3: {ACCENT_3};
  --card: #0b0e14; --card-border: #1a2030; --muted: {MUTED};
}}

/* A thin animated gradient bar across the top of every page */
[data-testid="stHeader"] {{ background: rgba(0,0,0,0.6); backdrop-filter: blur(8px); }}
[data-testid="stHeader"]::after {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 2px;
  background: linear-gradient(90deg, var(--accent), var(--accent2), var(--accent3), var(--accent));
  background-size: 300% 100%; animation: barflow 8s linear infinite;
}}
@keyframes barflow {{ from {{ background-position: 0% 0; }} to {{ background-position: 300% 0; }} }}

/* Soft glow behind the page */
[data-testid="stMain"] {{
  background:
    radial-gradient(900px 420px at 85% -10%, rgba(79,140,255,0.10), transparent 60%),
    radial-gradient(700px 380px at -10% 10%, rgba(139,92,246,0.08), transparent 60%),
    #000;
}}

/* Page title: gradient text that gently shifts */
[data-testid="stMain"] h1 {{
  background: linear-gradient(90deg, #ffffff 0%, #b9d0ff 35%, var(--accent3) 70%, #ffffff 100%);
  background-size: 250% auto; -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; animation: titleshine 9s ease-in-out infinite;
  letter-spacing: -0.02em;
}}
@keyframes titleshine {{ 0%, 100% {{ background-position: 0% center; }} 50% {{ background-position: 100% center; }} }}
[data-testid="stMain"] h2, [data-testid="stMain"] h3 {{ letter-spacing: -0.01em; }}
[data-testid="stMain"] h3::before {{
  content: ""; display: inline-block; width: 4px; height: 0.9em; margin-right: 10px; border-radius: 2px;
  background: linear-gradient(180deg, var(--accent), var(--accent2)); vertical-align: -0.08em;
}}

/* Content fades and rises in as a page loads, a few blocks at a time */
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div {{
  animation: rise 0.6s cubic-bezier(.2,.7,.2,1) both;
}}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(2) {{ animation-delay: .04s; }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(3) {{ animation-delay: .08s; }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(4) {{ animation-delay: .12s; }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(5) {{ animation-delay: .16s; }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(n+6) {{ animation-delay: .2s; }}
@keyframes rise {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}

/* KPI cards */
[data-testid="stMetric"] {{
  background: linear-gradient(180deg, #0d1118, #090b10); border: 1px solid var(--card-border);
  border-radius: 14px; padding: 16px 18px; transition: transform .25s ease, border-color .25s ease, box-shadow .25s ease;
}}
[data-testid="stMetric"]:hover {{
  transform: translateY(-3px); border-color: rgba(79,140,255,0.55);
  box-shadow: 0 10px 30px -12px rgba(79,140,255,0.45);
}}
[data-testid="stMetricLabel"] {{ color: var(--muted); letter-spacing: .01em; font-size: .85rem; }}
[data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] * {{
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}}
[data-testid="stMetricValue"] {{ font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.15; }}

/* Charts, tables, expanders and alerts sit on quiet cards */
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"], [data-testid="stExpander"], [data-testid="stImage"] {{
  border: 1px solid var(--card-border); border-radius: 14px; background: var(--card); padding: 6px;
  transition: border-color .25s ease;
}}
[data-testid="stPlotlyChart"]:hover, [data-testid="stDataFrame"]:hover {{ border-color: #2a3550; }}
[data-testid="stAlert"] {{ border-radius: 12px; border: 1px solid var(--card-border); }}
[data-testid="stMarkdownContainer"] table {{ border-collapse: collapse; width: 100%; }}
[data-testid="stMarkdownContainer"] th {{ background: #0b0e14; color: var(--muted); font-weight: 600; }}
[data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td {{ border: 1px solid var(--card-border) !important; }}
[data-testid="stMarkdownContainer"] tr:hover td {{ background: rgba(79,140,255,0.05); }}

/* Buttons and tabs */
.stButton > button, [data-testid="stFormSubmitButton"] > button {{
  background: linear-gradient(90deg, var(--accent), var(--accent2)); color: #fff; border: 0; font-weight: 600;
  transition: transform .2s ease, box-shadow .2s ease, filter .2s ease;
}}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{
  transform: translateY(-1px); box-shadow: 0 8px 24px -10px rgba(79,140,255,.8); filter: brightness(1.08); color: #fff;
}}
[data-baseweb="tab-highlight"] {{ background: linear-gradient(90deg, var(--accent), var(--accent3)); }}

/* Sidebar */
[data-testid="stSidebarNav"] a {{ border-radius: 8px; transition: background .2s ease, transform .2s ease; }}
[data-testid="stSidebarNav"] a:hover {{ transform: translateX(3px); }}

/* Hero block used on the overview page */
.hero {{ padding: 8px 0 6px; }}
.hero .eyebrow {{ color: var(--accent3); font-weight: 600; letter-spacing: .14em; text-transform: uppercase; font-size: .78rem; }}
.hero .sub {{ color: #aab3c5; font-size: 1.08rem; max-width: 900px; line-height: 1.6; }}
.pills {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 4px; }}
.pill {{
  border: 1px solid var(--card-border); background: #0b0e14; color: #cfd6e4; border-radius: 999px;
  padding: 6px 12px; font-size: .85rem; animation: rise .6s cubic-bezier(.2,.7,.2,1) both;
}}
.pill b {{ color: #fff; }}
.pill:nth-child(2) {{ animation-delay: .08s; }} .pill:nth-child(3) {{ animation-delay: .16s; }}
.pill:nth-child(4) {{ animation-delay: .24s; }} .pill:nth-child(5) {{ animation-delay: .32s; }}
.pulse {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--accent3); margin-right: 8px;
  box-shadow: 0 0 0 0 rgba(34,211,238,.6); animation: pulse 2.4s infinite; vertical-align: 1px; }}
@keyframes pulse {{ 0% {{ box-shadow: 0 0 0 0 rgba(34,211,238,.55); }} 70% {{ box-shadow: 0 0 0 9px rgba(34,211,238,0); }}
  100% {{ box-shadow: 0 0 0 0 rgba(34,211,238,0); }} }}

@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
}}
</style>
"""


def apply() -> None:
    """Register the dark chart template and inject the CSS. Safe to call on every rerun."""
    if "etf_dark" not in pio.templates:
        pio.templates["etf_dark"] = _plotly_template()
    pio.templates.default = "etf_dark"
    st.markdown(CSS, unsafe_allow_html=True)


def hero(eyebrow: str, title: str, subtitle: str, pills: list[str]) -> None:
    """Big opening block for the overview page."""
    st.markdown(
        f"""<div class="hero"><div class="eyebrow"><span class="pulse"></span>{eyebrow}</div></div>""",
        unsafe_allow_html=True,
    )
    st.title(title)
    st.markdown(
        f"""<div class="hero"><div class="sub">{subtitle}</div>
<div class="pills">{''.join(f'<span class="pill">{p}</span>' for p in pills)}</div></div>""",
        unsafe_allow_html=True,
    )
