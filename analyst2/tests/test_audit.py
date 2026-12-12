import unittest
from analyst2.audit_dataset import FEATURES, audit, timestamp

def example():
    row = dict.fromkeys(FEATURES, '1')
    row.update(opportunity_id='synthetic-1', pair_id='AAA_BBB', window_id='2020H2',
        asset_group='synthetic', decision_time='2020-12-01T21:00:00Z',
        feature_available_time='2020-12-01T21:00:00Z', selection_time='2020-07-01T00:00:00Z',
        formation_end='2020-06-30T21:00:00Z', entry_time='2020-12-02T14:30:00Z',
        exit_time='2020-12-04T14:30:00Z', outcome_available_time='2020-12-04T14:30:00Z',
        outcome='convergence', label='1')
    return row

class AuditTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(audit([example()])['errors'], [])
    def test_future_feature(self):
        row = example(); row['feature_available_time'] = '2020-12-02T00:00:00Z'
        self.assertTrue(audit([row])['errors'])
    def test_boundary_outcome(self):
        self.assertTrue(audit([example()], timestamp('2020-12-04T14:30:00Z'))['errors'])
    def test_duplicates(self):
        self.assertTrue(audit([example(), example()])['errors'])
    def test_censored_is_not_negative(self):
        row = example(); row.update(outcome='censored', label='', exit_time='', outcome_available_time='')
        report = audit([row])
        self.assertEqual(report['errors'], [])
        self.assertEqual(report['class_counts'], {})
        row['label'] = '0'
        self.assertTrue(audit([row])['errors'])
    def test_nonfinite(self):
        row = example(); row['vix'] = 'nan'
        self.assertTrue(audit([row])['errors'])
    def test_naive_timestamp(self):
        row = example(); row['decision_time'] = '2020-12-01'
        self.assertTrue(audit([row])['errors'])
    def test_target_mismatch(self):
        row = example(); row['label'] = '0'
        self.assertTrue(audit([row])['errors'])

if __name__ == '__main__':
    unittest.main()
