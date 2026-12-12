"""PLACEHOLDER. Syahid replaces this whole file in Phase VI (see handoff/PHASE_6_SPEC.md)."""
from app.lib.ui import placeholder

placeholder(
    "Pair explorer",
    "Syahid",
    "pick a window and one of its selected pairs to see both prices, the spread's z-score with the "
    "entry (±2), exit (±0.5) and stop (±3.5) lines, the pair's statistics, and every trade the "
    "backtester actually made on it.",
    ["data/processed/close.parquet", "results/pairs/selected_pairs.csv",
     "results/baselines/ml_nofilter_<split>_1x/trades.parquet", "results/phase5/ml_*_1x/trades.parquet"],
)
