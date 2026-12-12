"""PLACEHOLDER. Syahid replaces this whole file in Phase VI (see handoff/PHASE_6_SPEC.md)."""
from app.lib.ui import placeholder

placeholder(
    "ETF universe map",
    "Syahid",
    "every ETF as a dot on a 2D map of its PCA fingerprint for one formation window, coloured by its "
    "OPTICS cluster, so you can see which ETFs the method thinks behave alike.",
    ["data/processed/close.parquet", "data/processed/universe.csv", "results/pairs/clusters.csv"],
)
