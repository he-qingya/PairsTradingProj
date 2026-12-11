# ML-Assisted Statistical ETF Pairs Arbitrage

NUS Fintech Society ML/AI capstone. The team plan (Part A rules, phases, hand-off files) is the source of truth.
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

## Layout

| Folder | Owner | Holds |
|---|---|---|
| `common/` | Tech Lead | config.yaml, config.py, data.py, windows.py, spread.py, tests (backtester.py and metrics.py come in Phase III) |
| `data/processed/` | Tech Lead | Frozen prices, VIX, universe, windows |
| `data/universe_source.csv` | Tech Lead | The hand-picked ETF list the download reads |
| `scripts/download_data.py` | Tech Lead | The one-time download (already run) |
| `analyst1/` | Syahid | Data checks, PCA, clustering, pair screening, baselines |
| `analyst2/` | Qingya | Trade filter and evaluation (branch analyst2-data-audit) |
| `handoff/` | Phase owners | One note per phase |
