"""Reproduce archived official-case metrics without another API download."""
from pathlib import Path
import json
import sys

import pandas as pd

SNAPSHOT = Path(__file__).resolve().parent
sys.path.insert(0, str(SNAPSHOT.parents[1]))
import model as m
import analytics as a


def read(name):
    return pd.read_csv(
        SNAPSHOT / name, index_col=0, parse_dates=True,
        float_precision='round_trip')


if __name__ == '__main__':
    prices = read('prices.csv')
    returns = read('returns.csv')
    risk_free = read('risk_free.csv').iloc[:, 0]
    expected = pd.read_csv(
        SNAPSHOT / 'fresh_metrics.csv', index_col=0,
        float_precision='round_trip')
    manifest = json.loads((SNAPSHOT / 'manifest.json').read_text())
    fingerprint = a.fingerprint(prices, risk_free)
    assert fingerprint == manifest['fingerprint_prices_and_rf']
    result = m.run_scenario(returns, risk_free, 20, 10, 10000)
    pd.testing.assert_frame_equal(
        result['metrics'], expected, check_exact=True, check_names=False)
    print('PASS: archived input fingerprint and all official-case metrics match exactly.')
    print('This check uses archived real data and performs no new API download.')
