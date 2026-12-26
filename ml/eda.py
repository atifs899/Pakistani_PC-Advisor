"""Exploratory CPU diagnostics. No model is fitted for deployment."""
from collections import Counter
import math
import statistics as stats

from preprocessing.training import PROCESSED, read

FEATURES = ("blender_score", "cores", "threads", "boost_ghz", "release_year", "market_price_pkr")
PRICE = FEATURES[-1]


def load(folder=PROCESSED):
    """Cross-check CPU training targets against coverage before computing diagnostics."""
    training = read(folder / "cpu_training.csv")
    coverage = [r for r in read(folder / "cpu_coverage.csv") if not r["exclusion"]]
    index = {r["model"]: r for r in coverage}
    names = {r["model"] for r in training}
    if len(names) != len(training) or len(index) != len(coverage) or names != index.keys():
        raise ValueError("Training and coverage must contain the same unique included models")
    for row in training:
        ref = index[row["model"]]
        if not row["model"] or not row["socket"] or any(ref[k] != v for k, v in row.items()):
            raise ValueError(f"Missing or inconsistent values for {row['model']}")
        for k in FEATURES:
            value = float(row[k])
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"Invalid {k} for {row['model']}")
            row[k] = value
        for k in ("runs", "stores", "confirmed_stores"):
            row[k] = int(ref[k])
        row["brand"] = row["model"].split()[0]
    return training


def price_bounds(prices):
    """Return the lower and upper interquartile price fences for the analysis."""
    q1, _, q3 = stats.quantiles(prices, method="inclusive")
    margin = 1.5 * (q3 - q1)
    return q1 - margin, q3 + margin


def leave_one_out(scores, prices):
    """Each CPU is predicted once using only the other CPU models."""
    estimates, baseline = [], []
    for i, score in enumerate(scores):
        x = scores[:i] + scores[i + 1:]
        y = prices[:i] + prices[i + 1:]
        slope, intercept = stats.linear_regression(x, y)
        estimates.append(slope * score + intercept)
        baseline.append(stats.median(y))
    return estimates, baseline


def summary(rows):
    """Compare score-based CPU predictions with a held-out median baseline."""
    x = [r["blender_score"] for r in rows]
    y = [r[PRICE] for r in rows]
    if len(rows) < 4 or len(set(x)) < 3 or len(set(y)) < 2:
        raise ValueError("Insufficient distinct CPU scores or prices for diagnostics")
    predictions, baseline = leave_one_out(x, y)
    errors = [actual - pred for actual, pred in zip(y, predictions)]
    return dict(n=len(rows), median=stats.median(y), score=stats.median(x),
                r=stats.correlation(x, y), mae=stats.mean(map(abs, errors)),
                baseline=stats.mean(abs(a-b) for a, b in zip(y, baseline)),
                rmse=math.sqrt(stats.mean(e*e for e in errors)),
                r2=1 - sum(e*e for e in errors) / stats.variance(y) / (len(y)-1),
                predictions=predictions)


def analyze(rows):
    """Return feature correlations, subgroup metrics, price fences and socket counts."""
    cols = [[r[k] for r in rows] for k in FEATURES]
    matrix = [[stats.correlation(x, y) if len(set(x)) > 1 and len(set(y)) > 1 else None
               for x in cols] for y in cols]
    low, high = price_bounds(cols[-1])
    groups = {
        "All models": rows,
        "AMD": [r for r in rows if r["brand"] == "AMD"],
        "Intel": [r for r in rows if r["brand"] == "Intel"],
        "Multiple stores": [r for r in rows if r["stores"] >= 2],
        "Explicit stock": [r for r in rows if r["confirmed_stores"] > 0],
        "Both criteria": [r for r in rows if r["stores"] >= 2 and r["confirmed_stores"] > 0],
        "Inside price fences": [r for r in rows if low <= r[PRICE] <= high],
    }
    results = {k: summary(v) for k, v in groups.items()
               if len(v) >= 4 and len({r["blender_score"] for r in v}) >= 3
               and len({r[PRICE] for r in v}) >= 2}
    return matrix, results, (low, high), Counter(r["socket"] for r in rows)
