import json
from pathlib import Path
import tempfile
import unittest
import importlib.util
import numpy as np
import pandas as pd
import joblib
from analyst2.audit_dataset import audit
from analyst2.model_pipeline import prepare, run, predict, metrics
from analyst2.synthetic_data import opportunities

CONFIG = json.loads(Path(__file__).resolve().parents[1].joinpath('model_config.json').read_text())

class PipelineTests(unittest.TestCase):
    def test_counts_exclude_both_duplicate_rows(self):
        row = opportunities().iloc[0].to_dict()
        result = audit([row, row])
        self.assertEqual(result['valid_completed'], 0)
    def test_invalid_feature_excluded_from_completed(self):
        rows = opportunities().iloc[:2].to_dict('records')
        rows[0]['vix'] = 'nan'
        self.assertEqual(audit(rows)['valid_completed'], 1)
    def test_purge_cross_boundary(self):
        frame = opportunities()
        frame.loc[0, 'outcome_available_time'] = '2021-01-01T00:00:00Z'
        train, val, report = prepare(frame, CONFIG)
        self.assertNotIn(frame.loc[0, 'opportunity_id'], set(train.opportunity_id))
        self.assertEqual(report['split_counts']['excluded_or_purged'], 1)
    def test_final_test_refused(self):
        frame = opportunities()
        # Entire internally consistent future row, not just a malformed timestamp.
        for column in ['decision_time', 'feature_available_time', 'entry_time', 'exit_time', 'outcome_available_time']:
            frame.loc[0, column] = frame.loc[0, column].replace('2019', '2024')
        with self.assertRaisesRegex(ValueError, 'Final-test'):
            prepare(frame, CONFIG)
    def test_metrics_edge_cases(self):
        result = metrics([0, 0], [0.1, 0.2])
        self.assertIsNone(result['roc_auc'])
        self.assertIsNone(result['precision'])
    def test_training_roundtrip_and_scaler_is_train_only(self):
        frame = opportunities()
        config = {**CONFIG, 'logistic_c': [1], 'xgboost_depths': [], 'xgboost_estimators': 5}
        train, val, _ = prepare(frame, config)
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / 'results'
            result = run(frame, config, destination, synthetic=True)
            self.assertEqual(len(result['results']), 1)
            self.assertTrue(result['synthetic'])
            bundle = joblib.load(destination / 'logistic_C1.joblib')
            np.testing.assert_allclose(bundle['pipeline'].named_steps['standardscaler'].mean_,
                train[bundle['features']].astype(float).mean().to_numpy())
            for name in ('logistic_C1',):
                path = destination / (name + '.joblib')
                p = predict(path, val)
                self.assertTrue(np.isfinite(p).all())
                self.assertTrue(((p >= 0) & (p <= 1)).all())
                loaded = joblib.load(path)
                np.testing.assert_allclose(p, loaded['pipeline'].predict_proba(val[loaded['features']].astype(float))[:, 1])

    @unittest.skipUnless(importlib.util.find_spec('xgboost'), 'XGBoost must be installed to run tree integration test')
    def test_xgboost_roundtrip(self):
        config = {**CONFIG, 'logistic_c': [], 'xgboost_depths': [2], 'xgboost_estimators': 5}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'results'
            frame = opportunities()
            run(frame, config, output, synthetic=True)
            p = predict(output / 'xgboost_depth2.joblib', frame)
            self.assertTrue(np.isfinite(p).all())

    def test_threshold_cost_sensitivity_holds_threshold_fixed(self):
        from analyst2.portfolio_evaluation import compare_thresholds
        def fake_engine(predictions, threshold, cost_multiplier):
            return {'sharpe': 1 - abs(threshold - 0.6), 'trade_count': 30}
        result = compare_thresholds(None, fake_engine)
        self.assertEqual(result['threshold'], 0.6)
        self.assertEqual([r['threshold'] for r in result['cost_sensitivity']], [0.6, 0.6, 0.6])

    def test_no_eligible_threshold(self):
        from analyst2.portfolio_evaluation import compare_thresholds
        result = compare_thresholds(None, lambda *a, **k: {'sharpe': None, 'trade_count': 0})
        self.assertIsNone(result['threshold'])

class DashboardTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('streamlit'), 'Streamlit must be installed to run UI test')
    def test_pages_and_filters(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'dashboard.py')).run()
        self.assertFalse(app.exception)
        screener = Path(__file__).resolve().parents[2] / 'results' / 'phase5' / 'screener.csv'
        if screener.exists():
            self.assertEqual(len(app.dataframe[0].value), len(pd.read_csv(screener)))
            app.checkbox[0].check().run()
            self.assertLessEqual(len(app.dataframe[0].value), len(pd.read_csv(screener)))
        else:
            self.assertTrue(app.info)
        app.sidebar.radio[0].set_value('News tracker').run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)

if __name__ == '__main__':
    unittest.main()
