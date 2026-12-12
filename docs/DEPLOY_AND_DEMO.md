# Deploying the app and the backup demo video

## A. Deploy on Streamlit Community Cloud (about 10 minutes, free)

You need: the GitHub account that can see `ETF-Pair-Arbitrage-ML/PairsTradingProj`. Do this **after** the Phase VII
pull request is merged into `main`.

1. Go to **https://share.streamlit.io** and click **Continue with GitHub**. Approve the permissions it asks for
   (it needs to read the repo). If the repo doesn't show up later, click your avatar → **Settings** → **Linked
   accounts** and grant access to the **ETF-Pair-Arbitrage-ML** organisation.
2. Click **Create app** (top right) → **Deploy a public app from GitHub**.
3. Fill in:
   - **Repository:** `ETF-Pair-Arbitrage-ML/PairsTradingProj`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
   - **App URL:** pick something short, e.g. `etf-pairs-arbitrage` → `https://etf-pairs-arbitrage.streamlit.app`
4. Click **Advanced settings** → **Python version: 3.13** (matches what we test on). No secrets are needed. Save.
5. Click **Deploy**. The first build installs the libraries and takes about 5 to 10 minutes.
6. When it opens, click through every page in the sidebar. Then send the link to Lincoln's Claude, which adds it
   to the README and checks every page.

**Live link:** https://pairstradingproject-nus-ml.streamlit.app

**Updating:** every merge into `main` redeploys automatically within a minute or two.
**Sleeping:** a free app sleeps after a few days without visitors. The first visitor sees "wake up" and waits
about 30 seconds. **Open the app 10 minutes before presenting.**

## B. "Cloud Run ready" (optional, not needed for submission)

The repo has a tested `Dockerfile`. With a Google Cloud project that has billing turned on:

```bash
gcloud run deploy etf-pairs-app --source . --region asia-southeast1 --allow-unauthenticated --memory 2Gi
```

Cloud Run builds the image and gives a `https://...run.app` link. Locally: `docker build -t etf-pairs-app .` then
`docker run -p 8080:8080 etf-pairs-app`.

## C. Backup demo video (in case the live demo fails on the day)

Record on 14 Dec, after the app is deployed and Syahid's pages are in. Aim for **3 to 4 minutes**, 1080p,
screen plus voice. Tools: OBS Studio, or Windows **Win + Alt + R** (Xbox Game Bar), or macOS **Cmd + Shift + 5**.

**Before recording:** open the live app, wake it up, zoom the browser to 110-125%, close other tabs, collapse
nothing in the sidebar.

| Time | Page | What to click | What to say (short) |
|---|---|---|---|
| 0:00-0:30 | Project overview | Scroll to the headline | "We find ETF pairs that move together, bet on gaps closing, and test if ML can pick the good bets. Honest answer: not after costs." |
| 0:30-1:00 | ETF universe map | Pick window W01, OPTICS | "PCA turns each ETF into a fingerprint; OPTICS groups look-alikes. Grey dots fit no group." |
| 1:00-1:40 | Pair explorer | Pick a validation window and an ML pair with trades | "The gap's z-score: enter past ±2, take profit at ±0.5, stop at ±3.5. Each marker is a real backtest trade." |
| 1:40-2:30 | Backtest vs baselines | Final test → normal costs, then 2x | "Same backtester for everyone. Nothing beats cash beyond luck: t-stats all under 1. At 2x costs, cointegration's +1.55% becomes -14%." |
| 2:30-3:20 | Final test and model | Random-filter histogram, SHAP | "Validation looked good, the test didn't. Random filters beat our model 71.5% of the time. SHAP shows what the model used, not a proven edge." |
| 3:20-3:40 | Backtest (what-if) | Change entry to 2.5, run | "You can try other rules on past years, but that's exactly how people fool themselves. We froze ours before the test." |

Save as `demo_backup.mp4` in the team's shared drive (it's too big for GitHub). Put the link in the slides'
appendix and in the submission form if it allows.

**On the day:** keep the video open in a second tab. If the app hasn't loaded within 30 seconds, switch to the video
and keep talking.
