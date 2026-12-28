"""Evaluate the bundled ranker on independent pilot votes before any reviewer refit."""
import argparse
import csv
import json
from itertools import combinations
from statistics import mean

from ml.ranking import MODEL, load
from ml.ranking_data import OUT
from ml.train_ranker import matrix, metrics, rated


def report(groups, files):
    judged = list(rated(groups, files))
    ballots = {}
    for file in files:
        with open(file, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                ballots.setdefault((r["scenario"], r["reviewer"]), {})[r["build"]] = int(r["rating"])
    agreements = ties = comparisons = 0
    for g in groups:
        votes = [v for (sid, _), v in ballots.items() if sid == g["scenario"]]
        for left, right in combinations(votes, 2):
            for a, b in combinations(left.keys() & right.keys(), 2):
                product = (left[a] - left[b]) * (right[a] - right[b])
                if product == 0:
                    ties += 1
                else:
                    agreements += int(product > 0)
                    comparisons += 1
    agreement = agreements / comparisons if comparisons else None
    summary = dict(groups=len(judged), pairs=comparisons, tied_pairs=ties, agreement=agreement,
                   pilot_gate=len(judged) >= 16 and (agreement or 0) >= .7)
    model, source = load(MODEL, MODEL.stat().st_mtime_ns)
    if source != "simulated":
        raise ValueError("Use the original simulated model for this blinded comparison")
    for tag in ("rules", "assisted", "ranker"):
        values = []
        for g in judged:
            rows = g["rows"]
            scores = (model.predict(matrix([g], model.feature_name()), num_threads=1)
                      if tag == "ranker" else [r[tag] for r in rows])
            order = sorted(range(len(rows)), key=lambda i: (-scores[i], rows[i]["cost"]))
            values.append(metrics(g["y"], order))
        summary[tag] = {name: mean(v) for name, v in zip(("ndcg3", "top1", "pairwise"), zip(*values))}
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    with (OUT / "groups.jsonl").open(encoding="utf-8") as f:
        pilot = [g for line in f if (g := json.loads(line))["pilot"]]
    print(json.dumps(report(pilot, parser.parse_args().files), indent=2))
