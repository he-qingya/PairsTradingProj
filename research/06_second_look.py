"""Step 6: ONE labelled "second look" at 2024 to 4 Dec 2026 for the variant picked on train.

THIS IS NOT A CLEAN TEST. The official final test (Phase V, results/phase5/) was spent on 12 Dec 2026
and stays the official result. We have since seen those test results, so anything run on these years
now is a "second look": useful as a sanity check, never as proof. Rules:
  - the variant is read from out/selection.json, which was committed to git BEFORE this script ran
    (pre-registration: the commit history shows the pick could not depend on these numbers);
  - it runs once: it refuses to run if out/second_look/ already exists;
  - no tuning afterwards. Whatever it shows is reported as it is.
The frozen rules are run alongside; they must reproduce the official Phase V unfiltered ML-pairs result.

Run from the repo root:  python research/06_second_look.py
"""
import importlib.util
import json
import re

import lib
from lib import OUT

from research.engine import run_variant, with_overrides

DEST = OUT / "second_look"


def spec_for(name):
    m = re.fullmatch(r"entry ([\d.]+) / stop ([\d.]+)", name)
    if m:
        return {"cfg": dict(entry_z=float(m[1]), stop_z=float(m[2]))}
    m = re.fullmatch(r"exit ([\d.]+) / hold (\d+)", name)
    if m:
        return {"cfg": dict(exit_z=float(m[1]), max_hold_days=int(m[2]))}
    mod_spec = importlib.util.spec_from_file_location("variants", lib.ROOT / "research" / "03_variants.py")
    mod = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(mod)
    for fam in mod.FAMILIES.values():
        if name in fam:
            return fam[name]
    raise KeyError(name)


def main():
    if DEST.exists():
        raise SystemExit("The second look already ran once. Its results are in research/out/second_look/.")
    sel = json.loads((OUT / "selection.json").read_text())
    names = [sel["selected"], "frozen rules (reference)"]
    res = {"label": "SECOND LOOK (post-hoc), not a clean test. Official result: results/phase5/.",
           "selected_on_train": sel["selected"]}
    for name in names:
        spec = spec_for(name)
        c = with_overrides(lib.cfg, **spec.get("cfg", {}))
        kw = {k: spec[k] for k in ("sizing", "hedge", "lookback", "delta", "hold_halflife_k", "target_std") if k in spec}
        if "filter" in spec:
            kw["signal_filter"] = spec["filter"]
        if "pairs" in spec:
            kw["pair_filter"] = spec["pairs"]
        res[name] = {}
        for k in (1.0, 2.0, 4.0):
            t, e, m = run_variant(lib.pairs[lib.pairs.method == "ml"], lib.close, lib.open_, c, splits=("test",),
                                  cost_mult=k, second_look=True, **kw)
            res[name][f"{k:g}x"] = {"total_return": m["total_return"], "sharpe": m["sharpe"],
                                    "max_drawdown": m["max_drawdown"], "n_trades": m["n_trades"],
                                    "exit_reasons": m["exit_reasons"]}
    official = json.loads((lib.ROOT / "results/phase5/ml_nofilter_1x/metrics.json").read_text())
    res["check_frozen_matches_official_phase5"] = abs(
        res["frozen rules (reference)"]["1x"]["total_return"] - official["total_return"]) < 1e-9
    DEST.mkdir()
    (DEST / "results.json").write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps(res, indent=2, default=float))


if __name__ == "__main__":
    main()
