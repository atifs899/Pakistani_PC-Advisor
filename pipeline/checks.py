"""Catalog health and matched family-holdout comparisons."""
import csv
import json
from math import isfinite
from statistics import mean

from pipeline.stages import MODELS


def rows(path):
    """Read exported tables with or without a UTF-8 byte-order mark."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def prices(path):
    """Index unique training targets by key, rejecting empty or nonpositive data."""
    records = rows(path)
    values = {r["model"]: float(r["market_price_pkr"]) for r in records}
    if not values or len(values) != len(records) or not all(
            k and isfinite(v) and v > 0 for k, v in values.items()):
        raise ValueError(f"Invalid or duplicate training targets in {path.name}")
    return values


def catalog(home, name):
    """Summarize listing eligibility, observation dates and store snapshots."""
    folder = home / "data/processed"
    audit = rows(folder / f"{name}_audit.csv")
    offers = [r for r in audit if r["status"] != "exclude"]
    if not offers or not rows(folder / f"{name}_coverage.csv"):
        raise ValueError(f"No usable {name} offers or coverage")
    dates = [r["observed_utc"] for r in audit]
    return dict(listings=len(audit), eligible=len(offers), oldest=min(dates), newest=max(dates),
                snapshots=sorted({r["snapshot"] for r in audit}))


def inspect_prices(home, stage, names, report):
    """Record target changes and block excessive coverage loss before training."""
    for name in names:
        info = catalog(stage, name)
        report["catalogs"][name] = info
        for key in (MODELS[name] if name == "ram" else [name]):
            path = f"data/processed/{key}_training.csv"
            current = prices(stage / path)
            info[key + "_targets"] = len(current)
            if not (home / path).exists():
                continue
            old = prices(home / path)
            if len(current) < 0.7 * len(old):
                report["blocked"].append(f"{key} lost over 30% of training rows")
            jumps = {k: [old[k], v] for k, v in current.items()
                     if k in old and abs(v / old[k] - 1) >= 0.4}
            if jumps:
                report["price_changes"][key] = jumps


def validation(home, key):
    """Read the winner's family holdouts keyed by both model and validation group."""
    folder = home / "models"
    meta = json.loads((folder / f"{key}_model.json").read_text(encoding="utf-8"))
    if meta["component"] != key or not (folder / f"{key}_model.joblib").stat().st_size:
        raise ValueError(f"Incomplete {key} model")
    winner = meta["winner"]
    records = rows(folder / f"{key}_validation.csv")
    result = {(r["model"], r["family"]): (float(r["market_price_pkr"]), float(r["family_" + winner]))
              for r in records}
    if (not result or len(result) != len(records) or len(result) != meta["models"]
            or any(not isfinite(p) or p <= 0 or not isfinite(y) for p, y in result.values())):
        raise ValueError(f"Invalid validation results for {key}")
    return winner, result


def errors(predictions, targets, keys):
    """Compute MAE in PKR and MAPE in percent against the supplied reference targets."""
    gaps = [abs(predictions[k][1] - targets[k][0]) for k in keys]
    return dict(mae=mean(gaps), mape_pct=100 * mean(d / targets[k][0] for k, d in zip(keys, gaps)))


def training_path(home, key):
    """Map SSD variants to their shared table and other models to their own targets."""
    return home / "data/processed" / f"{'ssd' if key.startswith('ssd_') else key}_training.csv"


def matches(home, key, records):
    """Check saved validation prices against the active training table."""
    return prices(training_path(home, key)) == {k[0]: v[0] for k, v in records.items()}


def inspect_models(home, stage, names, report):
    """Score both generations on matching keys at current prices and record publication blockers."""
    for name in names:
        for key in MODELS[name]:
            winner, new = validation(stage, key)
            if not matches(stage, key, new):
                raise ValueError(f"{key} validation targets differ from training prices")
            info = dict(winner=winner, rows=len(new), family=errors(new, new, list(new)))
            report["models"][key] = info
            if not (home / "models" / f"{key}_model.joblib").exists():
                continue
            incumbent, old = validation(home, key)
            common = sorted(new.keys() & old.keys())
            info.update(previous=incumbent, matched=len(common))
            if len(common) < 0.7 * len(old):
                report["blocked"].append(f"{key} has less than 70% overlap with previous validation rows")
                continue
            # Score both sets of out-of-fold predictions against the same current prices.
            before = info["previous_matched"] = errors(old, new, common)
            after = info["new_matched"] = errors(new, new, common)
            for metric in before:
                if after[metric] > before[metric] * 1.10:
                    report["blocked"].append(f"{key} matched {metric} increased by over 10%")


def status(home, names):
    """Report local file health and return whether all requested model prices match."""
    healthy = True
    for name in names:
        try:
            info = catalog(home, name)
            print(f"{name}: {info['eligible']}/{info['listings']} eligible, "
                  f"observations {info['oldest']} to {info['newest']}")
            for key in MODELS[name]:
                winner, records = validation(home, key)
                current = matches(home, key, records)
                healthy &= current
                metrics = errors(records, records, list(records))
                print(f"  {key}: {winner}, {len(records)} rows, MAE Rs. {metrics['mae']:,.0f}, "
                      f"MAPE {metrics['mape_pct']:.2f}%, "
                      + ("prices match" if current else "training prices changed"))
        except (OSError, KeyError, ValueError) as exc:
            healthy = False
            print(f"{name} needs attention: {exc}")
    return healthy
