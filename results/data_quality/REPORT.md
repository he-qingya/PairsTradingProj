# Data-quality report (Phase II, B2 Step 1)

Checked the frozen Phase I files only: 100 ETFs, 4,005 trading days (2011-01-03 to 2026-12-04), plus 4,008 VIX days. Nothing was downloaded or changed.

## Headline

- **No gaps.** Once an ETF starts trading it has a close and an open on every market day (0 missing closes, 0 missing opens).
- **No bad prices.** 0 zero or negative prices.
- **6 ETFs start late** and sit out the early windows (below). Every window keeps at least 94 of the 100 ETFs.
- **65 one-day moves above 15%** across all ETFs and years. They are listed in `big_moves.csv` and kept as they are, because the big ones match known events (for example the March 2020 oil crash).

## ETFs per group

| Group | ETFs |
|---|---|
| bond | 14 |
| broad | 16 |
| commodity | 10 |
| country | 26 |
| sector | 34 |

## Late starters (dropped from windows whose formation starts before them)

| ETF | Group | First day | Windows missed |
|---|---|---|---|
| MCHI | country | 2011-03-31 | W01 to W01 (1) |
| USMV | broad | 2011-10-20 | W01 to W02 (2) |
| INDA | country | 2012-02-03 | W01 to W03 (3) |
| IEMG | country | 2012-10-24 | W01 to W04 (4) |
| XLRE | sector | 2015-10-08 | W01 to W10 (10) |
| XLC | sector | 2018-06-19 | W01 to W15 (15) |

## ETFs in each window

An ETF is used in a window only if it has a price on every formation day (B2 Step 2).

| Window | Split | Formation days | Trading days | ETFs in | Left out |
|---|---|---|---|---|---|
| W01 | train | 252 | 125 | 94 | IEMG INDA MCHI USMV XLC XLRE |
| W02 | train | 252 | 125 | 95 | IEMG INDA USMV XLC XLRE |
| W03 | train | 250 | 124 | 96 | IEMG INDA XLC XLRE |
| W04 | train | 249 | 128 | 97 | IEMG XLC XLRE |
| W05 | train | 252 | 124 | 98 | XLC XLRE |
| W06 | train | 252 | 128 | 98 | XLC XLRE |
| W07 | train | 252 | 124 | 98 | XLC XLRE |
| W08 | train | 252 | 128 | 98 | XLC XLRE |
| W09 | train | 252 | 125 | 98 | XLC XLRE |
| W10 | train | 253 | 127 | 98 | XLC XLRE |
| W11 | train | 252 | 125 | 99 | XLC |
| W12 | train | 252 | 126 | 99 | XLC |
| W13 | train | 251 | 125 | 99 | XLC |
| W14 | train | 251 | 126 | 99 | XLC |
| W15 | train | 251 | 124 | 99 | XLC |
| W16 | train | 250 | 128 | 100 | - |
| W17 | train | 252 | 125 | 100 | - |
| W18 | train | 253 | 128 | 100 | - |
| W19 | val | 253 | 124 | 100 | - |
| W20 | val | 252 | 128 | 100 | - |
| W21 | val | 252 | 124 | 100 | - |
| W22 | val | 252 | 127 | 100 | - |
| W23 | val | 251 | 124 | 100 | - |
| W24 | val | 251 | 126 | 100 | - |
| W25 | test | 250 | 124 | 100 | - |
| W26 | test | 250 | 128 | 100 | - |
| W27 | test | 252 | 122 | 100 | - |
| W28 | test | 250 | 128 | 100 | - |
| W29 | test | 250 | 123 | 100 | - |
| W30 | test | 251 | 110 | 100 | - |

## Biggest one-day moves (top 15 by size)

| Date | ETF | Close to close | Overnight gap at open |
|---|---|---|---|
| 2020-03-09 | XOP | -36.9% | -24.2% |
| 2020-03-09 | OIH | -32.2% | -24.2% |
| 2026-01-30 | SLV | -28.5% | -15.4% |
| 2020-03-12 | GDXJ | -26.3% | -9.7% |
| 2020-03-09 | USO | -25.3% | -21.9% |
| 2020-04-21 | USO | -25.1% | -14.9% |
| 2026-02-02 | UNG | -24.9% | -18.6% |
| 2020-03-18 | GDXJ | -24.7% | -7.2% |
| 2020-03-17 | GDXJ | +23.7% | +1.2% |
| 2020-03-16 | EWZ | -23.1% | -16.1% |
| 2020-03-18 | GDX | -22.8% | -5.4% |
| 2020-03-09 | BNO | -21.9% | -21.7% |
| 2020-03-10 | XOP | +21.8% | +28.2% |
| 2022-03-16 | FXI | +21.2% | +11.7% |
| 2022-03-16 | MCHI | +20.9% | +12.5% |

## Universe review (B2 Step 1)

- The list covers all five groups from the proposal. Sector is the largest group (34), so many candidate pairs are sector pairs.
- Near-duplicates (SPY/IVV/VOO, GLD/IAU, VWO/IEMG, AGG/BND) track the same index. Their spread is mostly noise, so the half-life rule (at least 1 day) usually rejects them. They are useful on a slide to show why the screen exists.
- Funds that closed (for example RSX, Russia) are not in the list, so there is a small survivorship bias. ETFs rarely close, so the effect is small.
- Suggested change: none needed for Phase II. Any change would need a new frozen download by the Tech Lead.

## What could go wrong

- Yahoo's adjusted prices are rebuilt after each dividend, so a re-download months later would differ slightly. That is why the data is frozen.
- The 2026 moves (SLV -29% on 30 Jan, EWZ, EWT in Nov) were not checked against a second source. They only affect test windows.
