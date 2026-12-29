"""Stateless web demo for the existing daily demand baseline."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
from statistics import mean
from flask import Flask, render_template, request, send_file
from src.main import read_sales, forecast, seasonal_forecast, multi_horizon_backtest

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
SAMPLE = Path(__file__).resolve().parent / "data" / "sample_daily_sales.csv"

def build_report(rows, window=7, horizon=7, test_days=14, season=7, method="seasonal_naive"):
    if not 1 <= window <= 90 or not 1 <= horizon <= 90 or not 1 <= season <= 90 or not horizon <= test_days <= 180:
        raise ValueError("Choose window, horizon and season from 1–90; test days must cover the horizon and be at most 180.")
    if len(rows) > 10000:
        raise ValueError("Use at most 10,000 observations.")
    if method not in ("moving_average", "seasonal_naive"):
        raise ValueError("Choose a supported forecast method.")
    methods = {"seasonal_naive": seasonal_forecast(rows, horizon, season), "moving_average": forecast(rows, window, horizon)}
    estimates = methods[method]
    alternative = methods["moving_average" if method == "seasonal_naive" else "seasonal_naive"]
    scores = multi_horizon_backtest(rows, window, horizon, test_days, season)
    return {"forecast": [{"date": day.isoformat(), "quantity": round(value, 3)} for day, value in estimates],
            "scores": [{"lead": int(lead), **metrics} for lead, metrics in scores.items()],
            "history": [{"date": day.isoformat(), "quantity": value} for day, value in rows[-90:]],
            "observations": len(rows), "method": method,
            "alternative": [{"date": day.isoformat(), "quantity": round(value, 3)} for day, value in alternative],
            "total": sum(value for _, value in estimates),
            "average": mean(value for _, value in estimates),
            "mae": {name: mean(metric[name + "_mae"] for metric in scores.values()) for name in methods}}

@app.get("/sample.csv")
def sample_csv():
    return send_file(SAMPLE, as_attachment=True, download_name="sample_daily_sales.csv")

@app.route("/", methods=["GET", "POST"])
def index():
    params = {"window": 7, "horizon": 7, "test_days": 14, "season": 7, "method": "seasonal_naive"}
    try:
        if request.method == "POST":
            params = {key: int(request.form.get(key, default)) if isinstance(default, int) else request.form.get(key, default)
                      for key, default in params.items()}
        upload = request.files.get("file")
        if upload and upload.filename:
            with TemporaryDirectory() as directory:
                path = Path(directory) / "sales.csv"
                upload.save(path)
                rows = read_sales(path)
            source = "Uploaded CSV (not retained)"
        else:
            rows = read_sales(SAMPLE)
            source = "Bundled synthetic sample"
        report = build_report(rows, **params)
        return render_template("index.html", params=params, report=report, source=source, error=None)
    except (ValueError, OSError, OverflowError, csv.Error):
        return render_template("index.html", params=params, report=None, source=None,
            error="Check that the file has date,quantity columns, consecutive dates, finite nonnegative quantities, and sufficient history for the selected settings."), 400

@app.errorhandler(413)
def too_large(_):
    return "CSV uploads must be under 1 MB.", 413

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
