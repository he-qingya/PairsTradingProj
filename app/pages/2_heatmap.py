"""PLACEHOLDER. Syahid replaces this whole file in Phase VI if time allows (see handoff/PHASE_6_SPEC.md)."""
from app.lib.ui import placeholder

placeholder(
    "Correlation heatmap",
    "Syahid",
    "how closely each ETF's daily returns moved with every other ETF's in one formation window, "
    "sorted by cluster so the groups show up as bright blocks.",
    ["data/processed/close.parquet", "results/pairs/clusters.csv"],
)
