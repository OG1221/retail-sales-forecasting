"""Backtest seven-day retail revenue forecasts on a daily series."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


HORIZON = 7
HISTORY = 28


def load_daily(path):
    """Read QVI transactions or a daily CSV with date and revenue columns."""
    if path.suffix.lower() == ".xlsx":
        rows = pd.read_excel(path, usecols=["DATE", "TOT_SALES"]).rename(
            columns={"DATE": "date", "TOT_SALES": "revenue"}
        )
        if pd.api.types.is_numeric_dtype(rows["date"]):
            rows["date"] = pd.to_datetime(rows["date"], unit="D", origin="1899-12-30")
    else:
        rows = pd.read_csv(path, usecols=["date", "revenue"])

    rows["date"] = pd.to_datetime(rows["date"], errors="raise").dt.normalize()
    rows["revenue"] = pd.to_numeric(rows["revenue"], errors="raise")
    if rows.empty or rows["date"].isna().any() or not np.isfinite(rows["revenue"]).all():
        raise ValueError("Provide non-empty data with valid dates and finite revenue.")

    # A missing date within the supplied interval represents zero recorded sales.
    return rows.groupby("date")["revenue"].sum().sort_index().asfreq("D", fill_value=0)


def feature_vector(values, dates, origin, step):
    day = dates[origin + step]
    return [
        values[origin],
        values[origin + step - 7],
        values[origin + step - 14],
        values[origin - 6 : origin + 1].mean(),
        values[origin - 27 : origin + 1].mean(),
        np.sin(2 * np.pi * day.day_of_week / 7),
        np.cos(2 * np.pi * day.day_of_week / 7),
    ]


def fit_predict_ridge(train, targets, row):
    center = train.mean(axis=0)
    scale = train.std(axis=0)
    scale[scale == 0] = 1
    x = (train - center) / scale
    y_mean = targets.mean()
    coefficients = np.linalg.solve(
        x.T @ x + np.eye(x.shape[1]), x.T @ (targets - y_mean)
    )
    return float(y_mean + ((row - center) / scale) @ coefficients)


def backtest(series, weeks):
    """Use successive weekly origins and refit with observations available that day."""
    first_origin = len(series) - weeks * HORIZON - 1
    if weeks < 1 or first_origin < HISTORY + HORIZON * 4:
        raise ValueError("Choose fewer evaluation weeks or provide more history.")

    values = series.to_numpy(dtype=float)
    dates = series.index
    rows = []
    for origin in range(first_origin, len(series) - HORIZON, HORIZON):
        for step in range(1, HORIZON + 1):
            train_origins = range(HISTORY - 1, origin - step + 1)
            train = np.asarray([feature_vector(values, dates, t, step) for t in train_origins])
            targets = np.asarray([values[t + step] for t in train_origins])
            prediction = fit_predict_ridge(train, targets, feature_vector(values, dates, origin, step))
            rows.append(
                {
                    "origin": dates[origin],
                    "date": dates[origin + step],
                    "horizon": step,
                    "actual": values[origin + step],
                    "seasonal_naive": values[origin + step - 7],
                    "ridge": prediction,
                }
            )
    return pd.DataFrame(rows)


def summarize(predictions):
    actual = predictions["actual"]
    denominator = actual.abs().sum()
    rows = []
    for model in ["seasonal_naive", "ridge"]:
        error = predictions[model] - actual
        rows.append(
            {
                "model": model,
                "mae": error.abs().mean(),
                "rmse": np.sqrt((error**2).mean()),
                "wape_pct": 100 * error.abs().sum() / denominator if denominator else np.nan,
            }
        )
    return pd.DataFrame(rows)


def demo_series():
    dates = pd.date_range("2024-01-01", periods=364)
    weekend = (dates.day_of_week >= 5).astype(int)
    rng = np.random.default_rng(42)
    revenue = 900 + 1.4 * np.arange(len(dates)) + 130 * weekend + rng.normal(0, 60, len(dates))
    return pd.Series(revenue, index=dates, name="revenue")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="QVI XLSX or daily CSV")
    source.add_argument("--demo", action="store_true", help="use synthetic revenue")
    parser.add_argument("--weeks", type=int, default=8, help="number of backtest weeks")
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        series = demo_series() if args.demo else load_daily(args.input)
        predictions = backtest(series, args.weeks)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    metrics = summarize(predictions)
    args.output.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(args.output / "predictions.csv", index=False)
    metrics.to_csv(args.output / "metrics.csv", index=False)
    print("Source:", "synthetic revenue" if args.demo else args.input.name)
    print(metrics.to_string(index=False, float_format=lambda x: f"{x:.2f}"))


if __name__ == "__main__":
    main()
