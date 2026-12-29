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

def seasonal_forecast(rows, horizon, season=7):
    """Repeat the last completed seasonal cycle without using future observations."""
    if season < 1 or horizon < 1 or horizon > 365 or len(rows) < season:
        raise ValueError('Need one complete season and a horizon from 1 to 365 days.')
    recent = [value for _, value in rows[-season:]]
    return [(rows[-1][0] + timedelta(days=step), recent[(step - 1) % season])
            for step in range(1, horizon + 1)]

def multi_horizon_backtest(rows, window, horizon, test_days, season=7):
    """Rolling-origin, fixed-origin forecasts scored separately for each lead time."""
    if min(window, horizon, test_days, season) < 1:
        raise ValueError('All settings must be positive.')
    start = len(rows) - test_days
    if start < max(window, season) or test_days < horizon:
        raise ValueError('Need adequate training history and test_days >= horizon.')
    errors = {lead: {'moving_average': [], 'seasonal_naive': []} for lead in range(1, horizon + 1)}
    for origin in range(start, len(rows) - horizon + 1):
        history = rows[:origin]
        predictions = {'moving_average': forecast(history, window, horizon),
                       'seasonal_naive': seasonal_forecast(history, horizon, season)}
        for lead in errors:
            actual = rows[origin + lead - 1][1]
            for method, prediction in predictions.items():
                errors[lead][method].append(abs(actual - prediction[lead - 1][1]))
    return {str(lead): {**{method + '_mae': mean(values) for method, values in groups.items()},
                        'origins': len(groups['moving_average'])} for lead, groups in errors.items()}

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
    parser.add_argument('--method', choices=['moving_average', 'seasonal_naive'], default='moving_average')
    parser.add_argument('--season', type=int, default=7)
    args = parser.parse_args()
    try:
        rows = read_sales(args.input)
        evaluation = backtest([value for _, value in rows], args.window, args.test_days)
        predictions = (forecast(rows, args.window, args.horizon) if args.method == 'moving_average'
                       else seasonal_forecast(rows, args.horizon, args.season))
        by_horizon = multi_horizon_backtest(rows, args.window, args.horizon, args.test_days, args.season)
    except (ValueError, OSError, csv.Error) as error: parser.error(str(error))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / 'forecast.csv').open('w', newline='', encoding='utf-8') as output:
        writer = csv.writer(output); writer.writerow(['date', 'predicted_quantity'])
        writer.writerows((day.isoformat(), round(value, 3)) for day, value in predictions)
    report = {'source': str(args.input), 'observations': len(rows), 'window': args.window,
              'horizon': args.horizon, 'method': args.method, 'season': args.season,
              'evaluation': evaluation, 'multi_horizon_evaluation': by_horizon,
              'limits': 'Moving-average and seasonal-naive teaching baselines. No causal, probabilistic, inventory optimization or production claim.'}
    (args.output_dir / 'evaluation.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
