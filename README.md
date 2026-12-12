# ML-Assisted Statistical ETF Pairs Arbitrage

NUS Fintech Society ML/AI capstone. **New to the repo? Read [START_HERE.md](START_HERE.md) first.** The team plan (Part A rules, phases, hand-off files) is the source of truth.
The full README comes in Phase VII; this section covers setup and the frozen data.

## Setup (Python 3.11 to 3.13)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pytest                 # run from the repo root
```

## Frozen data (Phase I)

The data was downloaded once and committed in `data/processed/`. **Do not call yfinance in your own code.**
Load it through the shared helpers:

```python
from common.data import load_close, load_open, load_vix, load_universe, load_windows
from common.config import load_config
from common.spread import fit_spread, pair_zscore, half_life, count_mean_crossings, engle_granger_pvalue
```

See `data/processed/DATA_VERSION.txt` for when and how it was downloaded, and `handoff/PHASE_1.md` for the Phase I hand-off.

## Pair selection and baselines (Phases II and III)

```bash
python -m analyst1.data_quality      # data-quality report -> results/data_quality/
python -m analyst1.select_pairs      # pairs for every window -> results/pairs/
python -m scripts.run_baselines      # baseline backtests (train + validation) -> results/baselines/
```

The backtester is `common/backtester.py` (`run_backtest(...)`); see `handoff/PHASE_2.md` and `handoff/PHASE_3.md`.
Test windows (2024 to 2026) are only traded in the single final run after the config freeze.

## Layout

| Folder | Owner | Holds |
|---|---|---|
| `common/` | Tech Lead | config.yaml, config.py, data.py, windows.py, spread.py, backtester.py, metrics.py, tests |
| `data/processed/` | Tech Lead | Frozen prices, VIX, universe, windows |
| `data/universe_source.csv` | Tech Lead | The hand-picked ETF list the download reads |
| `scripts/download_data.py` | Tech Lead | The one-time download (already run) |
| `scripts/run_baselines.py` | Tech Lead | Phase III baseline backtests (train and validation only) |
| `results/` | Phase owners | pairs/ and data_quality/ (Phase II), baselines/ (Phase III) |
| `docs/DIARY.md` | Everyone | Dated decision diary: what we tried, chose and rejected, and why |
| `notebooks/01_eda.ipynb` | Tech Lead | Standalone EDA for the slides (uses data to 2023 only) |
| `analyst1/` | Syahid | Data checks, PCA, clustering, pair screening, baselines |
| `analyst2/` | Qingya | Trade filter and evaluation (branch analyst2-data-audit) |
| `handoff/` | Phase owners | One note per phase |
