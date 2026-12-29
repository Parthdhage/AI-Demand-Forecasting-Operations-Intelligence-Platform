# PredictOps — daily demand baseline

This repository started as a placeholder for an AI demand-forecasting platform. The implemented version is intentionally smaller: a command-line **moving-average baseline** for one daily quantity series. It is a beginner forecasting exercise, not a completed AI operations platform.

## Run

Use Python 3.10+. No third-party packages or API keys are required.

```sh
python src/main.py --input data/sample_daily_sales.csv --window 7 --horizon 7 --test-days 14 --output-dir outputs
python -m unittest discover -s tests -v
```

The input must have date,quantity columns, one row per consecutive day, sorted oldest first. Quantities must be finite and nonnegative. Include zero-sales days explicitly; the program refuses missing/duplicate days rather than guessing.

It writes outputs/forecast.csv and outputs/evaluation.json. A seven-day mean predicts a flat quantity for the requested future horizon. Evaluation measures one-step walk-forward MAE over the last 14 observations and compares it with predicting yesterday's quantity. Each prediction uses only earlier observations. The final multi-day forecast and the one-step backtest are different tasks; do not claim the MAE measures all future horizons.

## Sample and limitations

data/sample_daily_sales.csv is a small, deterministic **synthetic teaching dataset**, not customer data. Results on it do not show business impact. This baseline has no promotions, holidays, confidence intervals, stockout handling, learned seasonal model, API or optimization dashboard. A seasonal-naive baseline is now implemented; a documented real dataset is the next step before adding complexity.

The original project name describes the earlier ambition, not implemented features. See [change notes](docs/CHANGES.md).

## Seasonal and multi-horizon evaluation

Use `--method seasonal_naive --season 7` to repeat the last completed weekly cycle. Each run reports rolling-origin MAE for both methods at every forecast lead; each origin uses only preceding observations. Choose `--test-days` at least as large as `--horizon`, with enough preceding history for both methods. These are baselines, not learned AI or inventory optimization.

## Web demo

Install `python -m pip install -r requirements.txt`, then run `python app.py`. The Flask interface runs the same existing forecast and backtesting functions against the synthetic example or an uploaded CSV. No database, API key or persistent file storage is required. Import this repository in Vercel as a Flask project. Uploads are limited to 1 MB and deleted after reading.

## Interactive showcase

Compare both baselines in the same chart, inspect a specific forecast day, compare rolling-origin MAE, download the example dataset, and export forecast values to CSV. No external service is needed.
