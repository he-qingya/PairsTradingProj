# Phase I hand-off: Foundations (Tech Lead)

**Status:** built and tested, waiting for Lincoln's review and merge (checkpoint CP1).
**Next phase:** Phase II (Syahid, pair selection) can start once this is merged into main.

## What was built, in plain English

1. **The ETF list (universe).** 100 well-known, heavily traded US ETFs in the five groups from the proposal:
   34 sector, 26 country, 16 broad market, 14 bond and 10 commodity. The hand-picked list is
   `data/universe_source.csv` (ticker, group, full name) so Syahid can review it easily.
2. **One frozen download.** Adjusted open and close prices for all 100 ETFs, plus the VIX "fear index",
   from 3 Jan 2011 to 4 Dec 2026 (4,005 trading days). Downloaded once from Yahoo Finance and saved in
   `data/processed/`. Nobody else downloads; everyone loads these files.
3. **The settings file.** `common/config.yaml` holds every number from the 7 rules (entry at z 2,
   exit at 0.5, stop at 3.5, 20-day timeout, $1,000 equal-dollar legs, 10 slots, 0.05% cost, 1% borrow fee,
   12/6/6-month windows, train/val/test dates, screening limits). Code reads numbers from here instead of
   typing them in.
4. **The rolling windows.** `common/windows.py` makes `windows.csv`: 30 windows, each 12 months of
   formation followed by 6 months of trading. 18 train (trading 2012 to 2020), 6 validation (2021 to 2023)
   and 6 test (2024 to 4 Dec 2026). Every start and end date is a real market day.
5. **The shared spread maths.** `common/spread.py` is the one copy of Rule 1 everyone uses:
   the OLS line on log prices, the spread, the z-score, half-life, mean crossings and the Engle-Granger
   cointegration p-value.
6. **Pinned libraries.** `requirements.txt` fixes exact versions of every library the whole project needs,
   including XGBoost and Streamlit. It installs cleanly in a fresh environment, which fixes the install
   problem Qingya hit earlier.
7. **Automatic checks.** 17 tests in `common/tests/`: the spread maths against hand-worked answers
   (including the plan's "spread 0.05, sigma 0.02 gives z = 2.5" example), the window rules, and the
   frozen files' formats.

## Files produced (A6 formats)

| File | What it holds |
|---|---|
| `data/processed/close.parquet`, `open.parquet` | Rows are trading dates, columns are the 100 tickers, adjusted prices. Blank before an ETF existed. |
| `data/processed/vix.parquet` | `date`, `vix_close` |
| `data/processed/universe.csv` | `ticker`, `group`, `inception_date` |
| `data/processed/windows.csv` | `window_id`, `formation_start`, `formation_end`, `trading_start`, `trading_end`, `split` |
| `data/processed/DATA_VERSION.txt` | Download time, yfinance version, row counts, late-starting ETFs, file checksums |
| `common/config.yaml`, `config.py`, `data.py`, `windows.py`, `spread.py` | Shared settings, loaders and maths |
| `scripts/download_data.py` | The one-time download (refuses to overwrite unless `--force`) |
| `requirements.txt`, `pytest.ini`, `README.md`, `.gitignore` | Setup |

## How to check it worked

```bash
python -m pip install -r requirements.txt
python -m pytest            # expect: 17 passed
```

Quick look at a real pair on the first window (formation 2011, trading Jan to Jun 2012):

| Pair | Beta | Half-life (days) | Mean crossings | Coint p-value | Passes B2 screen? |
|---|---|---|---|---|---|
| XLE / XOP | 0.78 | 5.8 | 35 | 0.012 | Yes |
| EWA / EWC | 0.80 | 8.5 | 19 | 0.18 | No (p too high) |
| GLD / IAU | 1.00 | 0.4 | 106 | 0.076 | No (half-life under 1, p too high) |
| SPY / IVV | 1.00 | 0.0 | 128 | 0.000 | No (half-life under 1) |

## How to use it (for Phase II onward)

```python
from common.config import load_config
from common.data import load_close, load_open, load_vix, load_universe, load_windows
from common.spread import fit_spread, compute_spread, pair_zscore, half_life, count_mean_crossings, engle_granger_pvalue
from common.windows import split_for_date, split_cutoff

cfg = load_config()
close, windows = load_close(), load_windows()
w = windows.iloc[0]
f = close.loc[w.formation_start:w.formation_end]
fit = fit_spread(f["XLE"], f["XOP"])          # alpha, beta, spread_mean, spread_std from formation only
z = pair_zscore(close.loc[w.trading_start:w.trading_end, "XLE"],
                close.loc[w.trading_start:w.trading_end, "XOP"], fit)
```

Run code from the repo root so `import common` works.

## Choices made while Lincoln was away (please confirm or change)

1. **Branch name.** The plan says `techlead-core`; this work is on `claude/project-thread-fxnc29` because
   that is the branch Claude's session is allowed to push to. It merges into main the same way.
2. **Universe of 100.** The top of the 80 to 100 range. A few near-duplicates are included on purpose
   (SPY/IVV/VOO, GLD/IAU, VWO/IEMG) because they are the cleanest pairs to explain. Six ETFs started
   after Jan 2011 and are blank before then: MCHI, USMV, INDA, IEMG, XLRE (Oct 2015), XLC (Jun 2018).
   No ETF in the list has closed, but RSX (Russia) and similar funds that did close were left out, so
   survivorship bias is small but not zero.
3. **Market days.** The price files keep only days SPY traded. The VIX file keeps all its own days, so it
   has 3 extra dates (US holidays in 2026 when VIX still printed). Every market day has a VIX value.
4. **Windows snapped to trading days.** Window dates are the first and last real market day inside each
   calendar range. The last trading window is cut short at 4 Dec 2026 (Jul to 4 Dec 2026).
5. **Spread std** uses the sample formula (ddof=1). **Half-life** uses the AR(1) formula
   -ln(2) / ln(1 + b), which is exact for daily data.
6. **Extra helpers** in `common/`: `data.py` (loaders), `config.py`, and an Engle-Granger p-value function in
   `spread.py`, so Syahid's screen and everyone else use exactly the same test.
7. **Library versions.** pandas is pinned to 2.3.3 and scikit-learn to 1.8.0 to stay inside the ranges in
   Qingya's `analyst2/requirements.txt`. Python 3.11 to 3.13.

## Known issues and open questions

- **Large one-day moves to review in Syahid's data-quality report.** None were changed in the frozen data:
  XOP/OIH/USO about -25 to -37% on 9 Mar 2020 (oil price war, real); SLV -29% on 30 Jan 2026;
  EWZ opened -26% on 26 Oct 2026; EWT swung -10% then +18% around 20 to 23 Nov 2026. The 2020 moves are
  real events; the 2026 ones look plausible but were not checked against a second source.
- **Near-duplicate pairs** (SPY/IVV, GLD/IAU) have spreads so small that costs swamp any profit, and their
  half-life is under 1 day, so the B2 screen already rejects them. Worth one line on a slide.
- **Repo transfer.** Qingya is moving the repo to Lincoln's GitHub organisation. GitHub keeps branches and
  pull requests and redirects the old link, so nothing here needs to change; teammates should update their
  `git remote` URL afterwards.
- **Config not frozen yet.** Lincoln freezes `common/config.yaml` after CP4.
- Not touched: `analyst2/` and the `analyst2-data-audit` branch.
