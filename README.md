# ML-Assisted Statistical ETF Pairs Arbitrage

NUS Fintech Society ML/AI capstone · **Lincoln You** (Tech Lead), **Muhammad Syahid** (Analyst 1), **He Qingya** (Analyst 2).

**Live app:** https://pairstradingproject-nus-ml.streamlit.app · **New to the repo?** Read [START_HERE.md](START_HERE.md) first.

We find pairs of US ETFs whose prices normally move together, bet on the gap closing when it stretches unusually
wide, and test whether a machine-learning **trade filter** can pick the bets worth taking. Everything runs through one
backtester with realistic costs, on 15 years of frozen daily data, with a final test that was run **once**.

## Headline result (honest)

Final test, **2 Jan 2024 to 4 Dec 2026**, normal costs, USD 10,000 account:

| Strategy | Return | Sharpe | Max drawdown | Trades | t-stat (Newey-West) | p-value |
|---|---:|---:|---:|---:|---:|---:|
| **ML pairs + trade filter (ours)** | **-1.68%** | **-0.51** | **-2.97%** | **31** | **-0.90** | **0.37** |
| ML pairs, no filter | -7.43% | -0.80 | -10.21% | 167 | -1.44 | 0.15 |
| Cointegration only | +1.55% | 0.10 | -12.76% | 651 | 0.20 | 0.84 |
| Distance (textbook) | -5.42% | -4.22 | -5.42% | 232 | -7.62 | <0.001 |
| Cash | 0.00% | 0.00 | 0.00% | 0 | n/a | n/a |

- **No strategy beat cash in a way we can tell apart from luck.** Every positive t-stat, in every period, is below 1.
- **The filter showed no real skill.** Test ROC-AUC 0.51 (0.5 = coin flip). 200 random filters taking the same number
  of trades averaged -0.80%, and 71.5% of them beat the model.
- **Validation (2021-2023) looked better** (+0.70%, Sharpe 0.21), but that period was used to choose the model.
  Random filters matched it there too, so the gain came from trading less, not from picking better.
- **Costs decide everything.** Cointegration-only's +1.55% becomes -14.4% at 2x costs. Distance loses in every period
  because its near-identical pairs (SPY/IVV) can't cover their fees.

Full numbers: [results/phase5/FINAL_TEST_REPORT.md](results/phase5/FINAL_TEST_REPORT.md). Every decision and why:
[docs/DIARY.md](docs/DIARY.md). Leakage checks: [docs/LEAKAGE_REVIEW.md](docs/LEAKAGE_REVIEW.md).

## How it works

| Step | What happens | Code |
|---|---|---|
| 1. Data | 100 US ETFs plus VIX, adjusted daily open and close, 3 Jan 2011 to 4 Dec 2026. Downloaded **once** and frozen. | `scripts/download_data.py`, `data/processed/` |
| 2. Rolling windows | 12-month formation, 6-month trading, step 6 months: 30 windows. Train 2012-2020, validation 2021-2023, test 2024-2026. | `common/windows.py` |
| 3. Pair selection | Daily returns → PCA (5 components) → OPTICS clusters. Inside each cluster keep pairs with Engle-Granger p < 0.05, half-life 1-60 days, 12+ mean crossings, beta > 0. | `analyst1/` |
| 4. Baselines | Distance (top 20 by price gap), cointegration-only (all pairs, same screen), ML pairs without filter, cash. | `analyst1/`, `scripts/run_baselines.py` |
| 5. Trading rules | Log-price spread fitted on formation only. Enter at \|z\| > 2, exit at \|z\| ≤ 0.5, stop at 3.5, timeout 20 days. Signal at close, fill at next open. 10 slots of USD 1,000 a side, equal dollars. Costs: 0.05% per leg per trade + 1%/yr borrow on shorts. | `common/spread.py`, `common/backtester.py`, `common/config.yaml` |
| 6. Trade filter | Label = converges before stop or timeout. 10 point-in-time features. Logistic regression vs XGBoost; threshold chosen by validation Sharpe after costs (XGBoost depth 3, 0.30). | `analyst2/` |
| 7. Final test | Config and model frozen (a test fails if they change), then one run on 2024-2026 with 1x/2x/4x costs, a 200-run random-filter check, and SHAP. | `analyst2/phase5.py`, `results/phase5/` |
| 8. Web app | Website (Next.js) showing every saved result interactively, plus a FastAPI engine that runs the real code for the Pair lab and what-if tools. The original Streamlit app still works. | `web/`, `api/`, `streamlit_app.py`, `app/` |

All strategy numbers live in [common/config.yaml](common/config.yaml) (frozen 12 Dec 2026).

## Run it

Python 3.11 to 3.13.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pytest                   # 100+ tests, from the repo root
streamlit run streamlit_app.py     # the Streamlit app at http://localhost:8501
```

The new website and its engine (details and deployment in [web/README.md](web/README.md)):

```bash
uvicorn api.main:app --reload      # engine + API docs at http://localhost:8000/docs
cd web && npm install && npm run dev   # website at http://localhost:3000
```

### With Docker (the same image runs on Google Cloud Run)

```bash
docker build -t etf-pairs-app .
docker run -p 8080:8080 etf-pairs-app      # open http://localhost:8080
```

Cloud Run (optional; needs a Google Cloud project with billing):
`gcloud run deploy etf-pairs-app --source . --region asia-southeast1 --allow-unauthenticated --memory 2Gi`.
The container listens on `$PORT`, which Cloud Run sets.

## Reproduce the results

Every result is already saved in `results/`. To rebuild the pre-test stages from the frozen data:

```bash
python -m analyst1.data_quality      # data-quality report        -> results/data_quality/
python -m analyst1.select_pairs      # pairs for every window     -> results/pairs/
python -m scripts.run_baselines      # baselines, train + val     -> results/baselines/
python -m analyst2.phase4            # opportunities, models, threshold (train + val only) -> results/phase4/, models/
python -m analyst2.random_filter     # 200 random filters on validation
python -m scripts.t_stats            # t-stats from saved equity curves -> results/stats/t_stats.csv
```

**Do not rerun the final test** (`python -m analyst2.phase5`). It was run once by design and refuses to run while
`results/phase5/` exists. Do not re-download data: `scripts/download_data.py` was run once on 11 Dec 2026
(see `data/processed/DATA_VERSION.txt`).

## The web app

| Page | Shows | Owner |
|---|---|---|
| Project overview | The idea, the honest headline, how the system works | Lincoln |
| **Pair lab** | **A tool:** pick any two of our ETFs and a learning year; it runs our 4-rule screen, draws the z-score and trades the next months with our rules and costs. Or search a whole ETF group for pairs that pass | Lincoln |
| ETF universe map | ETFs on a PCA map, coloured by cluster | Syahid (Phase VI) |
| Correlation heatmap | Return correlations sorted by cluster | Syahid (Phase VI, optional) |
| Pair explorer | One pair's prices, z-score with entry/exit/stop lines, and its trades | Syahid (Phase VI) |
| Backtest vs baselines | Equity curves, scoreboard with t-stats, cost stress test, a what-if explorer (train/val only, never saved) | Lincoln |
| Final test and model (SHAP) | Validation vs test, the random-filter check, SHAP, year/group breakdown, limitations | Lincoln, from Qingya's results |
| Pair screener | Selected pairs and z-scores on 4 Dec 2026 (frozen snapshot) | Qingya |
| News tracker | Forward-only demo with fictional data; never affects trades | Qingya |

The app never downloads data, trains a model, or writes files. The what-if explorer replays the backtester in memory
on train or validation years only. The Pair lab runs the shared screen and backtester in memory on any dates up to
4 Dec 2026; its results are exploration, not part of the tested strategy.

## Limitations

- **One test period** (about 3 years, 31 filtered trades): too short to prove or rule out a small edge.
- **Equal-dollar legs**, not beta-weighted, so many hedges are imperfect (beta sizing is future work).
- **Survivorship bias**: the 100 ETFs still exist today; funds that closed are missing.
- **Cost estimates**: real spreads, fees and borrow rates vary, and the results are very sensitive to them.
- **Validation was reused** to pick both the model and the threshold, so validation numbers are optimistic.
- The model predicts "probability the spread converges before stop or timeout", **not** a probability of profit.

Future work: beta-weighted sizing, a Kalman-filter hedge ratio, a larger universe including closed funds, a live
data pipeline with a scheduler, and the news tracker with real, point-in-time news.

## Repository layout

| Folder | Owner | Holds |
|---|---|---|
| `common/` | Lincoln | config.yaml (frozen), data loaders, windows, spread maths, backtester, metrics, tests (incl. leakage tests) |
| `data/processed/` | Lincoln | Frozen prices, VIX, universe, windows |
| `scripts/` | Lincoln | One-time download, baselines, t-stats, diary figures, EDA notebook builder |
| `analyst1/` | Syahid | Data quality, PCA, clustering, pair screening |
| `analyst2/` | Qingya | Opportunities, labels, features, models, final test, random filters |
| `models/` | Qingya | Frozen trade filter, threshold, feature order |
| `results/` | Phase owners | pairs/, baselines/, phase4/, phase5/, stats/ |
| `app/`, `streamlit_app.py` | Lincoln (shell), page owners | The web app; one file per page under `app/pages/` |
| `handoff/` | Phase owners | One plain-English hand-off per phase, plus the Phase VI spec |
| `docs/` | Everyone | Decision diary, leakage review, figures |
| `notebooks/` | Lincoln | EDA notebook (data to 2023 only) |

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: common` or `app` | Run commands from the repo root and start the app with `streamlit run streamlit_app.py`. Starting it with `streamlit run app/Home.py` makes a page opened by direct link on a fresh server fail until the home page has loaded once (a Streamlit quirk with folders named `pages/`). The live app uses `streamlit_app.py`, so it is not affected. |
| `pip install` fails on `xgboost` or `pyarrow` | Use Python 3.11 to 3.13 and upgrade pip: `python -m pip install --upgrade pip`. |
| `ImportError: ... parquet` | `pyarrow` didn't install; rerun `python -m pip install -r requirements.txt`. |
| A test in `test_config_frozen.py` fails | Someone changed `common/config.yaml` or `models/`. Revert it; both are frozen. |
| `analyst2.phase5` refuses to run | Intended: the final test runs once. Use the saved results. |
| The live app is slow the first time | The free host sleeps when idle; the first visit wakes it (about 30 seconds). |
