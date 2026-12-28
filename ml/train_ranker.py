"""Train a local LambdaRank model and evaluate on held-out budget bands."""
import argparse
import csv
import json
from collections import defaultdict
from statistics import median

import lightgbm as lgb
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from ml.ranking import MODEL, USAGES
from ml.ranking_data import OUT


def split(groups):
    """Keep both condition settings together and purge repeated hardware from fitting."""
    train, test = [], []
    for g in groups:
        if g["pilot"]:
            continue
        # Two contiguous test bands and a buffer on each side.
        b = g["budget"] // 1000
        if 110 <= b <= 140 or 300 <= b <= 350:
            test.append(g)
        elif not (100 <= b <= 150 or 290 <= b <= 360):
            train.append(g)
    held = {tuple(r["hardware"]) for g in test for r in g["rows"]}
    clean = []
    for g in train:
        rows = [r for r in g["rows"] if tuple(r["hardware"]) not in held]
        if len(rows) > 1:
            clean.append(dict(g, rows=rows))
    return clean, test


def labels(group):
    """Grade relative to the best simulated utility in the same choice set."""
    values = [r["proxy"] for r in group["rows"]]
    best = max(values)
    return np.array([sum(best - v <= margin for margin in (.08, .35, .85, 1.6))
                     for v in values], dtype=int)


def metrics(y, order):
    gains = 2.0 ** np.asarray(y) - 1
    discounts = np.log2(np.arange(min(3, len(y))) + 2)
    ideal = sum(sorted(gains, reverse=True)[:3] / discounts)
    dcg = sum(gains[order[:3]] / discounts)
    ranked = y[order]
    i, j = np.triu_indices(len(y), 1)
    unequal = ranked[i] != ranked[j]
    return (float(dcg / ideal) if ideal else None, float(y[order[0]] == max(y)),
            float(np.mean(ranked[i][unequal] > ranked[j][unequal])) if unequal.any() else None)


def matrix(groups, names):
    return np.array([[r["x"][k] for k in names] for g in groups for r in g["rows"]], dtype=float)


def fit(groups, names):
    model = lgb.LGBMRanker(n_estimators=90, num_leaves=15, learning_rate=.06, random_state=91,
                           n_jobs=1, verbosity=-1, deterministic=True, force_col_wise=True)
    model.fit(matrix(groups, names), np.concatenate([g["y"] for g in groups]),
              group=[len(g["rows"]) for g in groups], feature_name=names)
    return model.booster_


def evaluate(train, test, names):
    """All systems compare the same options, breaking equal scores by listed price."""
    x = matrix(train, names)
    scaler = StandardScaler().fit(x)
    ridge = Ridge().fit(scaler.transform(x), np.concatenate([g["y"] for g in train]))
    scores = {"linear": ridge.predict(scaler.transform(matrix(test, names)))}
    for tag, cols in [
        ("hardware", [k for k in names if not k.endswith(("_gap", "_estimated", "_error", "_share", "spend"))]),
        ("listed_prices", [k for k in names if not k.endswith(("_gap", "_estimated", "_error"))]),
        ("ranker", names)
    ]:
        scores[tag] = fit(train, cols).predict(matrix(test, cols), num_threads=1)
    details, offset = [], 0
    for g in test:
        rows = g["rows"]
        end = offset + len(rows)
        predictions = {tag: s[offset:end] for tag, s in scores.items()}
        predictions.update({tag: [r[tag] for r in rows] for tag in ("rules", "assisted")})
        for tag, s in predictions.items():
            order = sorted(range(len(rows)), key=lambda i: (-s[i], rows[i]["cost"]))
            ndcg, top, pair = metrics(g["y"], order)
            details.append(dict(scenario=g["scenario"], usage=g["usage"], method=tag,
                                ndcg3=ndcg, top1=top, pairwise=pair, cost=rows[order[0]]["cost"]))
        offset = end
    with (OUT / "evaluation.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(details[0]))
        writer.writeheader()
        writer.writerows(details)
    return {tag: {k: round(float(np.mean(v)), 5) if (v := [
        d[k] for d in details if d["method"] == tag and d[k] is not None]) else None
                  for k in ("ndcg3", "top1", "pairwise")} for tag in predictions}


def rated(groups, files):
    """Accept one judgment per reviewer and candidate. Never fill blanks with proxy labels."""
    known = {(g["scenario"], r["id"]) for g in groups for r in g["rows"]}
    votes = defaultdict(dict)
    for file in files:
        with open(file, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                key = row["scenario"], row["build"]
                user = row["reviewer"].strip()
                value = int(row["rating"])
                if not user or key not in known or not 0 <= value <= 4 or user in votes[key]:
                    raise ValueError("Invalid, duplicate or stale review")
                votes[key][user] = value
    for g in groups:
        ballots = [votes[g["scenario"], r["id"]] for r in g["rows"]]
        if not all(len(v) >= 3 for v in ballots):
            continue
        y = np.array([round(median(v.values())) for v in ballots])
        if len(set(y)) > 1:
            yield dict(g, y=y)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ratings", nargs="+", help="Blinded CSV exports for a separate reviewer model")
    args = parser.parse_args()
    with (OUT / "groups.jsonl").open(encoding="utf-8") as f:
        groups = [json.loads(line) for line in f]
    names = list(groups[0]["rows"][0]["x"])
    if args.ratings:
        final = list(rated(groups, args.ratings))
        if len(final) < 10:
            raise ValueError("Need at least ten complete, non-tied groups with three independent ratings per option")
        dest = OUT / "reviewer_ranker.json"
        report = dict(labels="reviewer", evaluated=False)
    else:
        train, test = split(groups)
        final = [g for g in groups if not g["pilot"]]
        for g in train + test + final:
            g["y"] = labels(g)
        if not train or not test:
            raise ValueError("Need train and holdout groups")
        report = dict(labels="simulated", train=len(train), test=len(test), metrics=evaluate(train, test, names))
        dest = MODEL
    model = fit(final, names)
    report.update(groups=len(final), examples=sum(len(g["rows"]) for g in final),
                  lightgbm=lgb.__version__, schema=1, tasks=list(USAGES))
    print(json.dumps(report, indent=2))
    bundle = dict(report, model=model.model_to_string())
    temp = dest.with_suffix(".tmp")
    temp.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    restored = lgb.Booster(model_str=json.loads(temp.read_text())["model"])
    sample = matrix(final[:1], names)
    np.testing.assert_allclose(restored.predict(sample, num_threads=1), model.predict(sample, num_threads=1))
    temp.replace(dest)


if __name__ == "__main__":
    main()
