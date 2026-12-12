# PairsLab website (Next.js)

The project's public website: every result from the frozen backtests, made interactive, plus the
Pair lab and what-if tools, which call the live Python engine in [`../api`](../api).

| Page | Route | Data |
|---|---|---|
| Overview | `/` | static |
| Universe map + correlation heatmap | `/universe` | static |
| Pair explorer | `/pairs` | static (z-scores computed in the browser from the saved fit) |
| Backtest vs baselines + what-if | `/backtest` | static, what-if uses the engine |
| Final test and model (SHAP, random filters) | `/model` | static |
| Screener | `/screener` | static |
| Pair lab | `/lab` | engine |
| Methodology and team | `/methodology` | static |
| News tracker (demo) | `/news` | static, fictional |

"Static" means JSON in `public/data/`, exported read-only from `results/` and `data/processed/` by

```bash
python -m scripts.export_web_data      # from the repo root; rerun if a saved result changes
```

`api/tests/test_web_data.py` fails if the shipped JSON stops matching the saved results.

## Run locally

```bash
# terminal 1, repo root: the engine
uvicorn api.main:app --reload            # http://localhost:8000/docs
# terminal 2: the site
cd web && npm install && npm run dev     # http://localhost:3000
```

The site looks for the engine at `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

## Deploy

- **Website on Vercel:** import the GitHub repo, set **Root Directory** to `web`, and add the environment
  variable `NEXT_PUBLIC_API_URL` = the engine's URL (for example `https://pairslab-engine.onrender.com`).
- **Engine on Render:** New > Blueprint > this repo. `render.yaml` builds `api/Dockerfile` on the free plan,
  with `/health` as the health check.
- **Keep-awake and monitoring:** set the repo variable `ENGINE_URL` (Settings > Secrets and variables >
  Actions > Variables). `.github/workflows/engine-monitor.yml` then pings `/health` every 10 minutes, which
  keeps the free server awake and emails the repo owner if it goes down. Live counters are at `/metrics`.

## Stack

Next.js 16 (App Router, static pages), Tailwind CSS 4, Apache ECharts, Motion, Geist fonts.
Design tokens live in `src/app/globals.css`; every chart shares the theme in `src/components/Chart.tsx`.
