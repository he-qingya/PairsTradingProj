"""Check the research engine reproduces the official baselines exactly (train and val, 1x)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd
from common.config import load_config
from common.data import load_close, load_open
from research.engine import run_variant

cfg = load_config(); close = load_close(); open_ = load_open()
pairs = pd.read_csv("results/pairs/selected_pairs.csv")
summ = pd.read_csv("results/baselines/summary.csv")
ok = True
for method, name in [("ml", "ml_nofilter"), ("distance", "distance"), ("coint", "coint")]:
    for split in ["train", "val"]:
        _, _, m = run_variant(pairs[pairs.method == method], close, open_, cfg, splits=(split,))
        import json
        ref = json.load(open(f"results/baselines/{name}_{split}_1x/metrics.json"))
        same = abs(m["total_return"] - ref["total_return"]) < 1e-12 and m["n_trades"] == ref["n_trades"] \
            and abs(m["sharpe"] - ref["sharpe"]) < 1e-9
        ok &= same
        print(name, split, round(m["total_return"], 6), ref["total_return"], m["n_trades"], ref["n_trades"], "OK" if same else "MISMATCH")
print("ALL MATCH" if ok else "MISMATCH")
