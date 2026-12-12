"""Pure functions behind Syahid's app pages and slide figures (Phase VI).

No Streamlit in this file, so every function can be unit-tested and reused by
analyst1/make_figures.py. Pages load the data (through app/lib/data.py), pass the
DataFrames in, and draw the Plotly figures these functions return.

Honesty rules this file follows (START_HERE.md and handoff/PHASE_6_SPEC.md):
- PCA and correlations use ONLY formation-window prices.
- Pair z-scores use the SAVED alpha, beta, mean and std from selected_pairs.csv. Nothing is refitted.
- The entry / exit / stop levels are read from the config, never typed here.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from analyst1.clustering import formation_returns, load_settings, pca_fingerprints
from common.spread import SpreadFit, pair_zscore

NOISE_COLOUR = "#4b5563"  # dim grey: ETFs in no group recede on the dark app background
# A qualitative palette with enough distinct colours for ~15 clusters, bright enough for the dark app theme.
CLUSTER_COLOURS = [
    "#4f8cff", "#ff9f5a", "#3ddc97", "#ff6b6b", "#b48cff", "#d4a373", "#f472b6", "#22d3ee",
    "#e5e55a", "#818cf8", "#fb7185", "#a3e635", "#fbbf24", "#c084fc", "#60a5fa", "#fb923c",
    "#34d399", "#a78bfa", "#cbd5e1", "#f87171",
]
PRICE_COLOURS = ("#4f8cff", "#ff9f5a")
EXIT_COLOURS = {"converge": "#2ca02c", "stop": "#d62728", "timeout": "#7f7f7f", "window_end": "#9467bd"}

TRADE_COLUMNS = ["entry_date", "exit_date", "direction", "exit_reason", "net_pnl"]


def cluster_colour(cluster_id: int) -> str:
    return NOISE_COLOUR if cluster_id < 0 else CLUSTER_COLOURS[int(cluster_id) % len(CLUSTER_COLOURS)]


def _formation_close(close: pd.DataFrame, window) -> pd.DataFrame:
    return close.loc[window.formation_start:window.formation_end]


# ---------------------------------------------------------------- universe map

def pca_map_data(close, window, clusters, universe, clusterer="optics") -> pd.DataFrame:
    """One row per ETF with a full formation year: ticker, group, cluster_id, pc1, pc2.

    Uses the same functions and settings as Phase II (analyst1.clustering), so the PCA
    fingerprints are exactly the ones that were clustered. cluster_id comes from the saved
    clusters.csv for this window and clusterer (-1 = fits no group).
    """
    rets = formation_returns(_formation_close(close, window))
    fp, evr = pca_fingerprints(rets, load_settings())
    saved = clusters[(clusters.window_id == window.window_id) & (clusters.clusterer == clusterer)]
    labels = saved.set_index("ticker")["cluster_id"]
    groups = universe.set_index("ticker")["group"]
    out = pd.DataFrame({
        "ticker": fp.index,
        "group": groups.reindex(fp.index).fillna("unknown").to_numpy(),
        "cluster_id": labels.reindex(fp.index).fillna(-1).astype(int).to_numpy(),
        "pc1": fp["PC1"].to_numpy(),
        "pc2": fp["PC2"].to_numpy(),
    })
    out.attrs["explained_variance"] = [float(v) for v in evr]
    return out


def universe_map_figure(map_df) -> go.Figure:
    """Scatter of pc1 vs pc2: one trace per cluster, 'no group' (-1) in light grey."""
    fig = go.Figure()
    for cid in sorted(map_df.cluster_id.unique()):
        part = map_df[map_df.cluster_id == cid]
        name = "No group" if cid < 0 else f"Cluster {cid}"
        fig.add_trace(go.Scatter(
            x=part.pc1, y=part.pc2, mode="markers+text", name=name,
            text=part.ticker, textposition="top center", textfont=dict(size=9),
            marker=dict(size=11 if cid >= 0 else 8, color=cluster_colour(cid),
                        line=dict(width=0.5, color="#000000")),
            customdata=np.stack([part.group, np.full(len(part), name)], axis=-1),
            hovertemplate="<b>%{text}</b><br>Group: %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
        ))
    fig.update_layout(
        xaxis_title="Theme 1 (PC1 loading, standardised)",
        yaxis_title="Theme 2 (PC2 loading, standardised)",
        legend_title="Cluster", height=560, margin=dict(t=30, l=10, r=10, b=10),
    )
    return fig


def cluster_table(map_df, pairs, window_id) -> pd.DataFrame:
    """Per cluster: its ETFs and how many selected ML pairs have both ETFs inside it."""
    ml = pairs[(pairs.window_id == window_id) & (pairs.method == "ml")]
    lookup = map_df.set_index("ticker")["cluster_id"]
    c1 = lookup.reindex(ml.etf1).to_numpy()
    c2 = lookup.reindex(ml.etf2).to_numpy()
    rows = []
    for cid, part in map_df.groupby("cluster_id"):
        rows.append({
            "cluster_id": int(cid),
            "n_etfs": len(part),
            "etfs": ", ".join(sorted(part.ticker)),
            "ml_pairs": 0 if cid < 0 else int(((c1 == cid) & (c2 == cid)).sum()),
        })
    out = pd.DataFrame(rows).sort_values("cluster_id")
    # "No group" goes last so the real clusters read first.
    return pd.concat([out[out.cluster_id >= 0], out[out.cluster_id < 0]], ignore_index=True)


# ---------------------------------------------------------------- pair explorer

def saved_fit(pair) -> SpreadFit:
    """The formation fit exactly as saved in selected_pairs.csv (never refitted)."""
    return SpreadFit(alpha=float(pair.alpha), beta=float(pair.beta),
                     spread_mean=float(pair.spread_mean), spread_std=float(pair.spread_std), n_obs=0)


def pair_series(close, pair, window) -> pd.DataFrame:
    """date, price1_norm, price2_norm (100 on the first day), z, phase, from formation_start to trading_end."""
    px = close.loc[window.formation_start:window.trading_end, [pair.etf1, pair.etf2]].dropna()
    z = pair_zscore(px[pair.etf1], px[pair.etf2], saved_fit(pair))
    out = pd.DataFrame({
        "date": px.index,
        "price1_norm": (px[pair.etf1] / px[pair.etf1].iloc[0] * 100).to_numpy(),
        "price2_norm": (px[pair.etf2] / px[pair.etf2].iloc[0] * 100).to_numpy(),
        "z": z.reindex(px.index).to_numpy(),
    })
    out["phase"] = np.where(out.date <= pd.Timestamp(window.formation_end), "formation", "trading")
    out.attrs.update(etf1=pair.etf1, etf2=pair.etf2,
                     formation_start=pd.Timestamp(window.formation_start),
                     formation_end=pd.Timestamp(window.formation_end))
    return out


def pair_trades(trades, window_id, etf1, etf2) -> pd.DataFrame:
    """The saved trades for this pair and window, sorted by entry date (may be empty)."""
    if trades is None or len(trades) == 0:
        return pd.DataFrame(columns=list(TRADE_COLUMNS))
    sel = trades[(trades.window_id == window_id) & (trades.etf1 == etf1) & (trades.etf2 == etf2)]
    return sel.sort_values("entry_date").reset_index(drop=True)


def direction_text(direction: int, etf1: str, etf2: str) -> str:
    """direction +1 = long etf1 / short etf2 (z was below -entry); -1 = the reverse."""
    return f"Long {etf1}, short {etf2}" if direction > 0 else f"Short {etf1}, long {etf2}"


def trade_table(trades, etf1, etf2) -> pd.DataFrame:
    """The plain-English trade table the page shows."""
    if trades is None or len(trades) == 0:
        return pd.DataFrame(columns=["Entry date", "Exit date", "Direction", "Exit reason", "Net P&L (USD)"])
    return pd.DataFrame({
        "Entry date": pd.to_datetime(trades.entry_date).dt.date,
        "Exit date": pd.to_datetime(trades.exit_date).dt.date,
        "Direction": [direction_text(d, etf1, etf2) for d in trades.direction],
        "Exit reason": trades.exit_reason.to_numpy(),
        "Net P&L (USD)": trades.net_pnl.round(2).to_numpy(),
    })


def _z_on(series: pd.DataFrame, dates) -> np.ndarray:
    z = series.set_index("date")["z"]
    return z.reindex(pd.to_datetime(dates), method="ffill").to_numpy()


def marker_points(series, trades):
    """Where to draw each trade: on the day the rule fired (z crossed the line), not the fill day.

    Entry: signal_date and signal_z (the trade fills at the next open). Exit: exit_signal_date and exit_z.
    Falls back to the z on entry_date / exit_date if those columns are missing.
    """
    if trades is None or len(trades) == 0:
        return [], [], [], []
    if {"signal_date", "signal_z"} <= set(trades.columns):
        ex, ey = list(trades.signal_date), list(trades.signal_z)
    else:
        ex, ey = list(trades.entry_date), list(_z_on(series, trades.entry_date))
    if {"exit_signal_date", "exit_z"} <= set(trades.columns):
        xx, xy = list(trades.exit_signal_date), list(trades.exit_z)
    else:
        xx, xy = list(trades.exit_date), list(_z_on(series, trades.exit_date))
    return ex, ey, xx, xy


def pair_explorer_figure(series, trades, cfg) -> go.Figure:
    """Top: both normalised prices. Bottom: z with ±entry, ±exit, ±stop lines from cfg, formation shaded,
    and entry / exit markers from the saved trades.

    Always 5 traces: price1, price2, z, entries, exits (the marker traces may be empty).
    """
    sig = cfg["signals"]
    etf1, etf2 = series.attrs.get("etf1", "ETF1"), series.attrs.get("etf2", "ETF2")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.45, 0.55],
                        subplot_titles=("Prices, both rescaled to 100 on the first day", "Spread z-score"))
    fig.add_trace(go.Scatter(x=series.date, y=series.price1_norm, name=etf1,
                             line=dict(color=PRICE_COLOURS[0], width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=series.date, y=series.price2_norm, name=etf2,
                             line=dict(color=PRICE_COLOURS[1], width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=series.date, y=series.z, name="z-score",
                             line=dict(color="#e6e8ee", width=1.2)), row=2, col=1)

    t = trades if trades is not None and len(trades) else pd.DataFrame(columns=TRADE_COLUMNS)
    ex, ey, xx, xy = marker_points(series, t)
    dirs = [direction_text(d, etf1, etf2) for d in t.direction]
    fills = [f"{d:%d %b %Y}" for d in pd.to_datetime(t.entry_date)]
    fig.add_trace(go.Scatter(
        x=ex, y=ey, mode="markers", name="Bet triggered",
        marker=dict(symbol="triangle-right", size=12, color="#4f8cff", line=dict(width=1, color="white")),
        customdata=np.stack([dirs, fills], axis=-1) if len(t) else None,
        hovertemplate="Signal %{x|%d %b %Y} (z %{y:.2f})<br>%{customdata[0]}<br>"
                      "Filled at the next open, %{customdata[1]}<extra></extra>"), row=2, col=1)
    reasons = list(t.exit_reason) if len(t) else []
    fig.add_trace(go.Scatter(
        x=xx, y=xy, mode="markers", name="Exit triggered",
        marker=dict(symbol="x", size=11, color=[EXIT_COLOURS.get(r, "#000") for r in reasons]),
        customdata=np.stack([reasons, t.net_pnl.astype(float).round(2)], axis=-1) if len(t) else None,
        hovertemplate="Exit signal %{x|%d %b %Y} (z %{y:.2f})<br>Reason: %{customdata[0]}<br>"
                      "Net P&L after costs: $%{customdata[1]}<extra></extra>"),
        row=2, col=1)

    levels = [(sig["entry_z"], "#4f8cff", "dash", "entry"),
              (sig["exit_z"], "#2ca02c", "dot", "exit"),
              (sig["stop_z"], "#d62728", "dash", "stop")]
    for level, colour, dash, label in levels:
        for sign in (1, -1):
            note = dict(annotation_text=f"{label} ±{level:g}", annotation_position="right",
                        annotation_font_size=10) if sign > 0 else {}
            fig.add_hline(y=sign * level, line=dict(color=colour, dash=dash, width=1), row=2, col=1, **note)
    fs, fe = series.attrs.get("formation_start"), series.attrs.get("formation_end")
    if fs is not None and fe is not None:
        for row in (1, 2):
            note = dict(annotation_text="formation window: alpha, beta, mean and std fitted here",
                        annotation_position="top left", annotation_font_size=10) if row == 1 else {}
            fig.add_vrect(x0=fs, x1=fe, fillcolor="#ffffff", opacity=0.05, line_width=0, row=row, col=1, **note)
    fig.update_layout(height=640, hovermode="closest", legend=dict(orientation="h", y=-0.06, x=0),
                      margin=dict(t=40, l=10, r=70, b=40))
    return fig


def describe_pair(pair) -> list[str]:
    """The saved statistics of one pair, in plain English."""
    hl = float(pair.half_life)
    p = float(pair.coint_pvalue)
    luck = "under 0.1%" if p < 0.001 else f"about {p * 100:.1f}%"
    lines = [
        f"**Hedge ratio (beta) {pair.beta:.2f}:** when {pair.etf2} moves 1%, {pair.etf1} has usually moved "
        f"about {pair.beta:.2f}%.",
        f"**Half-life {hl:.1f} trading days:** a stretched gap usually closes halfway back in about "
        f"{max(1, round(hl))} trading day{'s' if round(hl) != 1 else ''}.",
        f"**Cointegration p-value {p:.3f}:** if the two were not really linked, a gap this "
        f"'snappy' would show up by luck {luck} of the time.",
        f"**{int(pair.n_crossings)} mean crossings:** the gap crossed its average {int(pair.n_crossings)} times "
        f"in the 12-month formation window.",
        f"**Same ETF group: {'yes' if bool(pair.same_group) else 'no'}.** "
        + ("Both ETFs sit in the same group (sector, country, bond, commodity or broad market)."
           if bool(pair.same_group) else "The link crosses groups, so treat it with a little more suspicion."),
    ]
    return lines


# ---------------------------------------------------------------- heatmap (optional page)

def correlation_matrix(close, window, clusters, clusterer="optics") -> pd.DataFrame:
    """Correlation of formation-window daily returns, rows and columns ordered by cluster (no group last)."""
    rets = formation_returns(_formation_close(close, window))
    saved = clusters[(clusters.window_id == window.window_id) & (clusters.clusterer == clusterer)]
    labels = saved.set_index("ticker")["cluster_id"].reindex(rets.columns).fillna(-1).astype(int)
    order = sorted(rets.columns, key=lambda t: (labels[t] < 0, labels[t], t))
    corr = rets[order].corr()
    corr.attrs["cluster_id"] = labels[order].tolist()
    return corr


def heatmap_figure(corr) -> go.Figure:
    labels = corr.attrs.get("cluster_id")
    hover = None
    if labels is not None:
        cl = ["no group" if c < 0 else f"cluster {c}" for c in labels]
        hover = [[f"{cl[i]} / {cl[j]}" for j in range(len(cl))] for i in range(len(cl))]
    fig = go.Figure(go.Heatmap(
        z=corr.to_numpy(), x=list(corr.columns), y=list(corr.index), zmin=-1, zmax=1,
        colorscale=[[0, "#2b6cff"], [0.5, "#0b0e14"], [1, "#ff5a5a"]], colorbar=dict(title="corr"), customdata=hover,
        hovertemplate="%{y} vs %{x}<br>corr %{z:.2f}" + ("<br>%{customdata}" if hover else "") + "<extra></extra>",
    ))
    fig.update_layout(height=760, yaxis=dict(autorange="reversed"), xaxis=dict(tickfont=dict(size=8)),
                      margin=dict(t=20, l=10, r=10, b=10))
    fig.update_yaxes(tickfont=dict(size=8))
    return fig
