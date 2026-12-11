"""Deterministic fictional opportunities for plumbing checks, not market research."""
import numpy as np
import pandas as pd

def opportunities(seed=42):
    rng = np.random.default_rng(seed)
    rows = []
    for year in (2019, 2020, 2021, 2022, 2023):
        for i in range(36):
            decision = pd.Timestamp(f'{year}-02-01T21:00:00Z') + pd.Timedelta(days=i * 4)
            z = float(rng.normal(2.5, 0.3))
            label = int(rng.random() < (0.7 if z < 2.6 else 0.3))
            rows.append(dict(opportunity_id=f'fictional-{year}-{i}', pair_id=f'DEMO_{i % 3}',
                window_id=str(year), asset_group=('synthetic_bonds' if i % 2 else 'synthetic_equity'),
                decision_time=decision.isoformat(), feature_available_time=decision.isoformat(),
                selection_time=f'{year}-01-01T00:00:00Z', formation_end=f'{year-1}-12-31T21:00:00Z',
                entry_time=(decision + pd.Timedelta(hours=17)).isoformat(),
                exit_time=(decision + pd.Timedelta(days=5)).isoformat(),
                outcome_available_time=(decision + pd.Timedelta(days=5)).isoformat(),
                outcome='convergence' if label else 'stop', label=str(label), zscore=z,
                zscore_change_5d=float(rng.normal()), half_life=float(rng.uniform(2, 30)),
                spread_volatility_20d=float(rng.uniform(0.01, 0.5)),
                correlation_stability=float(rng.uniform(0, 0.2)), pair_age_sessions=i,
                same_asset_group=i % 2, vix=float(rng.uniform(12, 35)),
                spy_return_5d=float(rng.normal(0, 0.02))))
    return pd.DataFrame(rows).astype(str)
