"""Builds notebooks/01_eda.ipynb from the cells below, then executes it so outputs are saved.

Run from the repo root (needs: pip install nbformat nbclient ipykernel):
    python scripts/build_eda_notebook.py .
"""
import sys

import nbformat
from nbclient import NotebookClient

REPO = sys.argv[1]
md = nbformat.v4.new_markdown_cell
code = nbformat.v4.new_code_cell

cells = [
md("""# Exploratory data analysis (EDA)

A standalone tour of the frozen data, for the slides and for Q&A. Nothing in the pipeline depends on this notebook.

**Rule we keep here too:** apart from the coverage check, every chart uses data **up to 31 Dec 2023 only**
(training and validation years). The test years (2024 to 4 Dec 2026) stay unseen until the single final test,
so nothing we notice here can leak into choices.

Sections:
1. Coverage and gaps
2. How ETFs move together: correlation by group
3. Returns and volatility over time
4. VIX regimes (calm, normal, stressed)
5. Example spreads: why we screen pairs

Run from the repo root with Jupyter (`pip install jupyter`, then `jupyter notebook notebooks/01_eda.ipynb`)."""),
code("""import os, sys
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
os.chdir(ROOT); sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from common.data import load_close, load_open, load_vix, load_universe, load_windows
from common.spread import fit_spread, pair_zscore

close, vix, uni, windows = load_close(), load_vix(), load_universe(), load_windows()
group = uni.set_index("ticker")["group"]
CUTOFF = "2023-12-31"                      # end of validation; test years stay unseen
seen = close.loc[:CUTOFF]
rets = seen.pct_change(fill_method=None)
GROUP_COLOURS = {"broad": "#1b9e77", "sector": "#d95f02", "country": "#7570b3",
                 "bond": "#e7298a", "commodity": "#66a61e"}
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})
print(f"{close.shape[1]} ETFs, {len(close):,} trading days in total; {len(seen):,} days used below (to {CUTOFF})")"""),
md("""## 1. Coverage and gaps

Every ETF has a price on every market day once it starts trading. Six started after January 2011, so they
are left out of the early windows (a window needs a full year of prices)."""),
code("""first = close.apply(lambda s: s.first_valid_index())
late = first[first > close.index[0]].sort_values()
in_window = pd.Series({w.window_id: int(close.loc[w.formation_start:w.formation_end].notna().all().sum())
                       for w in windows.itertuples()})
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6), gridspec_kw={"width_ratios": [1, 1.4]})
ax = axes[0]
for i, (t, d) in enumerate(late.items()):
    ax.barh(i, (close.index[-1] - d).days / 365.25, left=mdates.date2num(d) / 365.25 + 1970, color=GROUP_COLOURS[group[t]])
ax.set_yticks(range(len(late)), [f"{t} ({group[t]})" for t in late.index])
ax.set_xlabel("Year"); ax.set_title("The 6 late starters: years with prices")
ax = axes[1]
ax.bar(in_window.index, in_window.values, color="#1b9e77")
ax.set_ylim(90, 101); ax.set_ylabel("ETFs usable"); ax.set_title("ETFs with a full year of prices, per window")
ax.tick_params(axis="x", rotation=90, labelsize=7)
fig.tight_layout(); plt.show()
print("Missing prices after each ETF's first day:",
      int(sum(close.loc[first[t]:, t].isna().sum() for t in close)))"""),
md("""## 2. How ETFs move together: correlation by group

Daily-return correlations, 2011 to 2023, sorted by group. Bright blocks on the diagonal mean ETFs in the same
group move together, which is why most good pairs come from inside a group. Bonds stand apart: they barely move
with stocks, and sometimes move the other way."""),
code("""order = uni.sort_values(["group", "ticker"])["ticker"].tolist()
corr = rets[order].corr()
fig, ax = plt.subplots(figsize=(10, 9))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
bounds = uni.sort_values(["group", "ticker"]).groupby("group", sort=False).size().cumsum()
for b in bounds[:-1]:
    ax.axhline(b - 0.5, color="black", lw=0.8); ax.axvline(b - 0.5, color="black", lw=0.8)
mids = bounds - uni.groupby("group").size().reindex(bounds.index) / 2
ax.set_xticks(mids - 0.5, bounds.index, rotation=0); ax.set_yticks(mids - 0.5, bounds.index)
ax.set_title("Correlation of daily returns, 2011 to 2023 (100 ETFs, grouped)")
fig.colorbar(im, ax=ax, shrink=0.7, label="correlation")
plt.show()
within = {g: corr.loc[group[group == g].index, group[group == g].index].where(~np.eye((group == g).sum(), dtype=bool)).stack().mean()
          for g in GROUP_COLOURS}
print("Average correlation inside each group:", {g: round(float(v), 2) for g, v in within.items()})
print("Average correlation across all pairs:", round(float(corr.where(~np.eye(len(corr), dtype=bool)).stack().mean()), 2))"""),
md("""## 3. Returns and volatility over time

Left: growth of $1 in an equal-weight basket of each group. Right: how bumpy each group is
(60-day volatility, yearly terms). Note the March 2020 Covid spike and the 2022 rate shock, when even bonds fell."""),
code("""fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))
for g, col in GROUP_COLOURS.items():
    members = group[group == g].index
    basket = rets[members].mean(axis=1).fillna(0)
    axes[0].plot((1 + basket).cumprod(), color=col, label=g, lw=1.4)
    vol = rets[members].rolling(60).std().mean(axis=1) * np.sqrt(252)
    axes[1].plot(vol, color=col, label=g, lw=1.2)
axes[0].set_title("Growth of $1, equal-weight by group"); axes[0].legend(frameon=False)
axes[1].set_title("60-day volatility (annualised)"); axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
fig.tight_layout(); plt.show()
yearly = rets.groupby(rets.index.year).apply(lambda r: (1 + r.mean(axis=1).fillna(0)).prod() - 1)
print("Equal-weight return of all 100 ETFs by year:"); print(yearly.map("{:+.1%}".format).to_string())"""),
md("""## 4. VIX regimes

The VIX is the market's "fear gauge". We split days into calm (below 15), normal (15 to 25) and stressed
(above 25). In stressed markets almost everything falls together, so pair gaps can blow out. That is why VIX
is one of the trade-filter features in Phase IV."""),
code("""v = vix.set_index("date")["vix_close"].loc[:CUTOFF]
regime = pd.cut(v, [0, 15, 25, 1000], labels=["calm (<15)", "normal (15-25)", "stressed (>25)"])
fig, ax = plt.subplots(figsize=(13, 3.6))
ax.plot(v, color="#333333", lw=0.8)
ax.axhspan(0, 15, color="#1b9e77", alpha=0.12); ax.axhspan(15, 25, color="#e6ab02", alpha=0.12)
ax.axhspan(25, v.max() * 1.05, color="#d95f02", alpha=0.12)
ax.set_ylim(0, v.max() * 1.05); ax.set_title("VIX, 2011 to 2023, shaded by regime"); ax.set_ylabel("VIX")
plt.show()
stock_etfs = group[group.isin(["broad", "sector", "country"])].index
avg_corr = {}
for name, days in regime.groupby(regime, observed=True).groups.items():
    r = rets.loc[rets.index.intersection(days), stock_etfs]
    c = r.corr().where(~np.eye(len(stock_etfs), dtype=bool)).stack().mean()
    avg_corr[name] = c
summary = pd.DataFrame({"share of days": regime.value_counts(normalize=True).sort_index(),
                        "avg correlation between stock ETFs": pd.Series(avg_corr)})
print(summary.round(2).to_string())"""),
md("""## 5. Example spreads: why we screen pairs

Each panel shows a pair's z-score: the formation year (grey, used to fit the line) and the six trading months
after it (colour). The dashed lines are the entry (±2), exit (±0.5) and stop (±3.5) levels.

1. **A good pair:** KBE vs XLF (two US bank ETFs). Cointegrated, half-life about a week; the gap snaps back.
2. **A near-twin:** IVV vs SPY (both track the S&P 500). The gap is tiny (std about 0.0005, i.e. 0.05%), so even
   a "2 sigma" gap of 0.1% is smaller than our 0.2% round-trip fees. The distance method keeps picking pairs like this.
3. **A fluke:** TLH (long-term bonds) vs XOP (oil drillers) passed the cointegration test in 2019 by luck. Its beta is
   negative (-0.32): the two tend to move in opposite directions, so a long/short position in them is a doubled
   market bet, not a hedge. In March 2020 the gap blew out to z = -12, far past the stop. Clustering would never
   have put these two together. About 1 in 5 cointegration-only pairs had a negative beta, against 8 of 461 ml pairs,
   so on 12 Dec 2026 the screen was changed to reject any pair with a negative beta."""),
code("""def plot_pair(ax, wid, a, b, title):
    w = windows.set_index("window_id").loc[wid]
    f = close.loc[w.formation_start:w.formation_end]
    fit = fit_spread(f[a], f[b])
    z_form = pair_zscore(f[a], f[b], fit)
    t = close.loc[w.trading_start:w.trading_end]
    z_trade = pair_zscore(t[a], t[b], fit)
    ax.plot(z_form, color="#999999", lw=0.9, label="formation (fit)")
    ax.plot(z_trade, color="#1b9e77", lw=1.3, label="trading")
    for lvl, ls in [(2, "--"), (-2, "--"), (0.5, ":"), (-0.5, ":"), (3.5, "-."), (-3.5, "-.")]:
        ax.axhline(lvl, color="#d95f02" if abs(lvl) == 3.5 else "#555555", ls=ls, lw=0.7)
    ax.set_title(f"{title}\\n{a} vs {b}, window {wid}: beta {fit.beta:.2f}, spread std {fit.spread_std:.4f}", fontsize=10)
    ax.set_ylabel("z-score")
    loc = mdates.AutoDateLocator(); ax.xaxis.set_major_locator(loc); ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))

fig, axes = plt.subplots(3, 1, figsize=(12, 10))
plot_pair(axes[0], "W01", "KBE", "XLF", "Good: same theme, the gap snaps back")
plot_pair(axes[1], "W01", "IVV", "SPY", "Near-twin: real but too small to trade after fees")
plot_pair(axes[2], "W17", "TLH", "XOP", "Fluke: passed the test by luck, then broke apart")
axes[2].set_ylim(-12, 12); axes[0].legend(frameon=False, loc="upper right")
fig.tight_layout(); plt.show()"""),
md("""## What to take away

- The data is clean: no gaps, no bad prices. Only six ETFs start late.
- ETFs in the same group move together. That is the raw material for pairs, and why clustering is a sensible first step.
- Markets change: 2020 and 2022 were very different from the calm years, and correlations jump when the VIX is high.
- A pair can pass a statistical test and still be useless (a near-twin) or a fluke (bonds against oil). That is why we
  cluster first, screen second, and then let the trade filter judge each signal."""),
]

nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
path = f"{REPO}/notebooks/01_eda.ipynb"
NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": f"{REPO}/notebooks"}}).execute()
nbformat.write(nb, path)
print("wrote", path)
