"""Adapter contract for validation thresholds; no independent backtester."""
import math

def compare_thresholds(validation_predictions, backtest, thresholds=(0.3, 0.4, 0.5, 0.6, 0.7, 0.8),
                       minimum_trades=20, cost_multipliers=(1, 2, 4)):
    """backtest(predictions, threshold=..., cost_multiplier=...) -> metrics dict.

    Caller supplies VALIDATION predictions only and the shared engine adapter.
    Engine must simulate chronological capacity, allocation, execution and all costs.
    Returns base-cost selection plus sensitivity at that same selected threshold.
    Minimum count and Sharpe/tie-break objective are provisional team choices.
    """
    if backtest is None:
        raise ValueError('The shared backtester adapter is required')
    if minimum_trades < 1 or not thresholds or any(not 0 <= t <= 1 for t in thresholds):
        raise ValueError('Need positive minimum trades and probability thresholds in [0,1]')
    rows = []
    for threshold in thresholds:
        result = dict(backtest(validation_predictions, threshold=threshold, cost_multiplier=1))
        rows.append({**result, 'threshold': threshold})
    eligible = [r for r in rows if r.get('sharpe') is not None
                and math.isfinite(r['sharpe']) and r.get('trade_count', 0) >= minimum_trades]
    if not eligible:
        return {'threshold': None, 'validation': rows, 'cost_sensitivity': [],
                'reason': 'No candidate meets the agreed eligibility rule'}
    selected = max(eligible, key=lambda r: (r['sharpe'], r['threshold']))['threshold']
    sensitivity = [{**dict(backtest(validation_predictions, threshold=selected, cost_multiplier=m)),
                    'cost_multiplier': m, 'threshold': selected} for m in cost_multipliers]
    return {'threshold': selected, 'validation': rows, 'cost_sensitivity': sensitivity}
