"""Run synthetic-only model plumbing end to end."""
import argparse
import json
from pathlib import Path
from model_pipeline import run
from synthetic_data import opportunities

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    config = json.loads(Path(__file__).with_name('model_config.json').read_text())
    result = run(opportunities(), config, args.output, synthetic=True)
    print('SYNTHETIC ONLY: saved', len(result['results']), 'model candidates to', args.output)
