"""Audit proposed convergence-labelled opportunities; no third-party dependencies."""
import argparse
import csv
import json
import math
from collections import Counter
from datetime import datetime

FEATURES = ('zscore', 'zscore_change_5d', 'half_life', 'spread_volatility_20d',
            'correlation_stability', 'pair_age_sessions', 'same_asset_group',
            'vix', 'spy_return_5d')
REQUIRED = ('opportunity_id', 'pair_id', 'window_id', 'asset_group', 'decision_time',
            'feature_available_time', 'selection_time', 'formation_end', 'entry_time',
            'exit_time', 'outcome_available_time', 'outcome', 'label') + FEATURES

def timestamp(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError('timestamp must include timezone')
    return dt

def audit(rows, cutoff=None):
    errors, ids, keys = [], set(), set()
    counts, groups, labels, missing = Counter(), Counter(), Counter(), Counter()
    censored = 0
    completed = []
    id_counts = Counter(r.get('opportunity_id') for r in rows)
    decision_counts = Counter()
    for row in rows:
        try:
            decision_counts[(row.get('pair_id'), row.get('window_id'), timestamp(row.get('decision_time')))] += 1
        except (ValueError, TypeError, AttributeError):
            pass
    for number, row in enumerate(rows, 2):
        previous_errors = len(errors)
        def fail(message):
            errors.append({'row': number, 'message': message})
        absent = [k for k in REQUIRED if k not in row]
        if absent:
            fail('Missing columns: ' + ', '.join(absent))
            continue
        for k in ('opportunity_id', 'pair_id', 'window_id', 'asset_group'):
            if not row[k]:
                fail('Empty ' + k)
        identity = row['opportunity_id']
        if id_counts[identity] > 1:
            fail('Duplicate opportunity_id')
        ids.add(identity)
        try:
            d, f, s, formation, entry = [timestamp(row[k]) for k in
                ('decision_time', 'feature_available_time', 'selection_time', 'formation_end', 'entry_time')]
            key = (row['pair_id'], row['window_id'], d)
            if decision_counts[key] > 1:
                fail('Duplicate pair/window/decision')
            keys.add(key)
            counts[str(d.year)] += 1
            groups[row['asset_group']] += 1
            if not formation <= s <= d < entry or f > d:
                fail('Invalid availability, selection, or execution chronology')
            if cutoff is not None and d >= cutoff:
                fail('Decision is outside training cutoff')
            outcome = row['outcome']
            if outcome == 'censored':
                censored += 1
                if row['label'] or row['exit_time'] or row['outcome_available_time']:
                    fail('Censored example must have blank label and outcome timestamps')
            else:
                expected = {'convergence': '1', 'stop': '0', 'timeout': '0'}.get(outcome)
                if expected is None or row['label'] != expected:
                    fail('Outcome/label mismatch')
                else:
                    labels[row['label']] += 1
                end, available = timestamp(row['exit_time']), timestamp(row['outcome_available_time'])
                if not entry <= end <= available:
                    fail('Invalid outcome chronology')
                if cutoff is not None and available >= cutoff:
                    fail('Outcome unavailable before training cutoff')
        except (ValueError, TypeError, AttributeError) as exc:
            fail('Invalid timestamp: ' + str(exc))
        for k in FEATURES:
            try:
                value = float(row[k])
                if not math.isfinite(value):
                    raise ValueError()
                if k in ('half_life', 'vix') and value <= 0:
                    fail(k + ' must be positive')
                if k in ('spread_volatility_20d', 'correlation_stability', 'pair_age_sessions') and value < 0:
                    fail(k + ' must be nonnegative')
                if k == 'same_asset_group' and value not in (0, 1):
                    fail(k + ' must be binary')
                if k == 'pair_age_sessions' and not value.is_integer():
                    fail(k + ' must be an integer')
            except (ValueError, TypeError):
                missing[k] += 1
                fail('Missing/nonfinite/nonnumeric feature: ' + k)
        if len(errors) == previous_errors and row['outcome'] != 'censored':
            completed.append((str(d.year), row['asset_group'], row['label']))
    completed_breakdown = Counter(completed)
    if not rows:
        errors.append({'row': None, 'message': 'Empty dataset'})
    return dict(rows=len(rows), errors=errors, by_decision_year=dict(counts),
                by_asset_group=dict(groups), class_counts=dict(labels),
                censored=censored, invalid_features=dict(missing),
                valid_completed=len(completed),
                completed_class_counts=dict(Counter(x[2] for x in completed)),
                completed_by_year_group_label=[dict(year=y, asset_group=g, label=l, count=n)
                    for (y, g, l), n in sorted(completed_breakdown.items())],
                warning='Counts describe supplied rows, including invalid rows. Audit is not proof of point-in-time correctness.')


def audit_opportunities(opportunities, universe, cfg):
    """Audit the real A6 opportunity table; keep the older CSV audit above intact."""
    import numpy as np
    import pandas as pd
    from analyst2.opportunities import FEATURES

    frame = opportunities.copy()
    groups = universe.set_index("ticker")["group"].to_dict()
    frame["group"] = [groups[a] if groups[a] == groups[b] else
                      " + ".join(sorted((groups[a], groups[b])))
                      for a, b in zip(frame.etf1, frame.etf2)]
    frame["year"] = frame.signal_date.dt.year
    values = frame[list(FEATURES)].to_numpy(dtype=float)
    bad_features = ~np.isfinite(values)
    train_end = pd.Timestamp(cfg["windows"]["splits"]["train"][1])
    val_end = pd.Timestamp(cfg["windows"]["splits"]["val"][1])
    purge = ((frame.split.eq("train") & frame.exit_date.gt(train_end)) |
             (frame.split.eq("val") & frame.exit_date.gt(val_end)))
    duplicates = int(frame.opp_id.duplicated().sum())
    report = {
        "rows": int(len(frame)), "duplicate_opp_ids": duplicates,
        "missing_feature_rows": int(bad_features.any(axis=1).sum()),
        "complete_feature_rows": int((~bad_features.any(axis=1)).sum()),
        "missing_by_feature": {name: int(bad_features[:, i].sum()) for i, name in enumerate(FEATURES)},
        "purged_boundary_outcomes": int(purge.sum()),
        "class_counts": {str(k): int(v) for k, v in frame.label.value_counts().items()},
        "by_split_method": frame.groupby(["split", "method"]).size().rename("n").reset_index().to_dict("records"),
        "by_year_group_label": frame.groupby(["year", "group", "label"]).size().rename("n").reset_index().to_dict("records"),
    }
    if duplicates or purge.any() or frame.split.eq("test").any():
        raise ValueError(f"Opportunity audit failed: {report}")
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_path')
    parser.add_argument('--cutoff', type=timestamp)
    args = parser.parse_args()
    with open(args.csv_path, newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        absent = set(REQUIRED) - set(reader.fieldnames or [])
        if absent:
            parser.error('Missing columns: ' + ', '.join(sorted(absent)))
        rows = list(reader)
    result = audit(rows, args.cutoff)
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result['errors']))

if __name__ == '__main__':
    main()
