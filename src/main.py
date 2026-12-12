"""A small daily-demand baseline using only the Python standard library."""
import argparse
import csv
from datetime import date, timedelta
import json
import math
from pathlib import Path
from statistics import mean

def read_sales(path):
    rows = []
    with Path(path).open(newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ['date', 'quantity']: raise ValueError('CSV header must be date,quantity.')
        for line, row in enumerate(reader, 2):
            try:
                day = date.fromisoformat(row['date'])
                quantity = float(row['quantity'])
            except (TypeError, ValueError) as error: raise ValueError(f'Invalid date or quantity at row {line}.') from error
            if not math.isfinite(quantity) or quantity < 0: raise ValueError(f'Quantity must be finite and nonnegative at row {line}.')
            if rows and day != rows[-1][0] + timedelta(days=1): raise ValueError('Dates must be consecutive, unique and sorted; include zero-sales days explicitly.')
            rows.append((day, quantity))
    if not rows: raise ValueError('CSV must contain daily observations.')
    return rows

def backtest(values, window, test_days):
    if window < 1 or test_days < 1 or len(values) < window + test_days:
        raise ValueError('Need at least window + test_days observations, with both settings positive.')
    moving_errors, naive_errors = [], []
    for index in range(len(values) - test_days, len(values)):
        # Only observations before this day may be used to predict it.
        predicted = mean(values[index-window:index])
        moving_errors.append(abs(values[index] - predicted))
        naive_errors.append(abs(values[index] - values[index-1]))
    return {'method': 'One-step walk-forward on the final test_days; each next day can use earlier actual observations.',
            'test_days': test_days, 'moving_average_mae': mean(moving_errors), 'last_value_mae': mean(naive_errors)}

def forecast(rows, window, horizon):
    if window < 1 or horizon < 1 or horizon > 365 or len(rows) < window:
        raise ValueError('Use a positive window, enough observations and a horizon from 1 to 365 days.')
    estimate = mean(value for _, value in rows[-window:])
    # A flat baseline is deliberate: it does not pretend to model promotions or seasonality.
    return [(rows[-1][0] + timedelta(days=step), estimate) for step in range(1, horizon + 1)]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--window', type=int, default=7)
    parser.add_argument('--horizon', type=int, default=7)
    parser.add_argument('--test-days', type=int, default=14)
    parser.add_argument('--output-dir', type=Path, default=Path('outputs'))
    args = parser.parse_args()
    try:
        rows = read_sales(args.input)
        evaluation = backtest([value for _, value in rows], args.window, args.test_days)
        predictions = forecast(rows, args.window, args.horizon)
    except (ValueError, OSError, csv.Error) as error: parser.error(str(error))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / 'forecast.csv').open('w', newline='', encoding='utf-8') as output:
        writer = csv.writer(output); writer.writerow(['date', 'predicted_quantity'])
        writer.writerows((day.isoformat(), round(value, 3)) for day, value in predictions)
    report = {'source': str(args.input), 'observations': len(rows), 'window': args.window,
              'horizon': args.horizon, 'evaluation': evaluation,
              'limits': 'Moving-average teaching baseline. No causal, probabilistic, inventory optimization or production claim.'}
    (args.output_dir / 'evaluation.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
