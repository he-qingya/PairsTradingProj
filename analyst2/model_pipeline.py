"""Development-only model comparison. Final test and portfolio evaluation are separate."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
from importlib.metadata import version, PackageNotFoundError
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from analyst2.audit_dataset import FEATURES, audit

def metrics(y, probabilities, threshold=0.5):
    y, p = np.asarray(y, dtype=int), np.asarray(probabilities, dtype=float)
    if not len(y):
        return {'n': 0, 'roc_auc': None, 'precision': None, 'brier': None}
    positive = p >= threshold
    return {'n': len(y), 'roc_auc': float(roc_auc_score(y, p)) if len(set(y)) == 2 else None,
            'precision': float(precision_score(y, positive)) if positive.any() else None,
            'brier': float(brier_score_loss(y, p))}

def prepare(frame, config):
    if config['target'] != 'convergence_before_stop_or_timeout':
        raise ValueError('This scaffold supports only the agreed provisional convergence target.')
    frame = frame.rename(columns=config.get('column_map', {})).copy()
    if frame.columns.duplicated().any():
        raise ValueError('Column mapping produces duplicate columns')
    records = frame.fillna('').astype(str).to_dict('records')
    report = audit(records)
    if report['errors']:
        raise ValueError('Dataset audit failed: ' + json.dumps(report['errors'][:5]))
    decisions = pd.to_datetime(frame['decision_time'], utc=True)
    available = pd.to_datetime(frame['outcome_available_time'], utc=True, errors='coerce')
    start, val_start, test_start = [pd.Timestamp(config[k]) for k in
        ('train_start', 'validation_start', 'test_start')]
    if any(x.tzinfo is None for x in (start, val_start, test_start)) or not start < val_start < test_start:
        raise ValueError('Split boundaries must be timezone-aware and strictly increasing')
    # Do not evaluate or train on final-test rows, even if supplied accidentally.
    if (decisions >= test_start).any():
        raise ValueError('Final-test rows supplied to development runner; remove them first')
    complete = frame['outcome'].ne('censored')
    train_mask = complete & (decisions >= start) & (decisions < val_start) & (available < val_start)
    val_mask = complete & (decisions >= val_start) & (decisions < test_start) & (available < test_start)
    train, validation = frame.loc[train_mask].copy(), frame.loc[val_mask].copy()
    for subset in (train, validation):
        subset.loc[:, list(FEATURES)] = subset[list(FEATURES)].astype(float)
        subset['label'] = subset['label'].astype(int)
    if train.empty or validation.empty or train['label'].nunique() < 2:
        raise ValueError('Need both training classes and nonempty train/validation sets')
    report['split_counts'] = {'train': len(train), 'validation': len(validation),
                             'excluded_or_purged': int((~(train_mask | val_mask)).sum())}
    return train, validation, report

def candidates(config):
    for c in config['logistic_c']:
        yield f'logistic_C{c}', make_pipeline(SimpleImputer(strategy='median'), StandardScaler(),
            LogisticRegression(C=c, max_iter=2000, random_state=config['seed']))
    for depth in config['xgboost_depths']:
        from xgboost import XGBClassifier
        yield f'xgboost_depth{depth}', make_pipeline(SimpleImputer(strategy='median'),
            XGBClassifier(max_depth=depth, n_estimators=config['xgboost_estimators'],
                          learning_rate=0.05, eval_metric='logloss', n_jobs=1,
                          random_state=config['seed']))

def run(frame, config, output_dir, synthetic=False):
    train, val, report = prepare(frame, config)
    models = list(candidates(config))
    if not models:
        raise ValueError('Configure at least one model candidate')
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for name, pipeline in models:
        pipeline.fit(train[list(FEATURES)].astype(float), train['label'])
        p = pipeline.predict_proba(val[list(FEATURES)].astype(float))[:, 1]
        predictions = val[['opportunity_id', 'pair_id', 'decision_time', 'asset_group', 'label']].copy()
        predictions['probability'] = p
        predictions['year'] = pd.to_datetime(predictions.decision_time, utc=True).dt.year
        breakdown = []
        for (year, group), part in predictions.groupby(['year', 'asset_group']):
            breakdown.append({'year': int(year), 'asset_group': group,
                **metrics(part.label, part.probability, config['diagnostic_threshold'])})
        results.append({'model': name, **metrics(val.label, p, config['diagnostic_threshold']),
                        'by_year_group': breakdown})
        bundle = {'pipeline': pipeline, 'features': list(FEATURES), 'config': config,
                  'synthetic': synthetic, 'trading_threshold': None}
        joblib.dump(bundle, output / f'{name}.joblib')
        predictions.to_csv(output / f'{name}_validation.csv', index=False)
    try:
        xgboost_version = version('xgboost')
    except PackageNotFoundError:
        xgboost_version = None
    payload = {'synthetic': synthetic, 'target': config['target'], 'audit': report,
               'config': config, 'results': results, 'trading_threshold': None,
               'data_sha256': hashlib.sha256(frame.to_csv(index=False).encode()).hexdigest(),
               'versions': {'python': platform.python_version(), 'sklearn': sklearn.__version__,
                            'xgboost': xgboost_version, 'pandas': pd.__version__, 'numpy': np.__version__},
               'notice': 'Development classification results only. No strategy returns or final-test evaluation.'}
    (output / 'development_results.json').write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return payload

def predict(bundle_path, features):
    """Load only trusted joblib artifacts. Input features must already follow saved definitions."""
    bundle = joblib.load(bundle_path)
    matrix = features[bundle['features']].astype(float)
    if not np.isfinite(matrix.to_numpy()).all():
        raise ValueError('Inference features must be finite under the current strict contract')
    return bundle['pipeline'].predict_proba(matrix)[:, 1]

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_path')
    parser.add_argument('--config', default=str(Path(__file__).with_name('model_config.json')))
    parser.add_argument('--output', required=True, help='New directory; existing results are never overwritten')
    parser.add_argument('--synthetic', action='store_true', help='Mark fixture-based results as synthetic')
    args = parser.parse_args()
    run(pd.read_csv(args.csv_path, dtype=str, keep_default_na=False),
        json.loads(Path(args.config).read_text()), args.output, args.synthetic)
