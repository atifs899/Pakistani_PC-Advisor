"""Freeze local candidate lists for training, evaluation and blinded reviews."""
import csv
import hashlib
import json
from math import log2
from pathlib import Path

from ml.ranking import features
from pipeline import HOME
from recommendation.build import USAGES, recommend_build
from recommendation.shortlist import cost, identity
from ui.catalog import CATEGORIES

OUT = HOME / "output" / "ranking"
PILOT = Path(__file__).resolve().parents[1] / "docs/ranking/pilot.csv"


def proxy(x, usage):
    """Illustrative teaching policy. Never interpret these labels as buyer votes."""
    cpu, gpu = log2(1 + x["cpu"]), log2(1 + x["gpu"])
    ram, disk = log2(x["ram"]), log2(x["storage"])
    if usage == "Gaming":
        value = gpu + .45 * cpu + .4 * log2(x["vram"]) + .6 * min(ram, 4) + .24 * min(disk, 10)
    elif usage == "Programming":
        value = cpu + .75 * min(ram, 5) + .38 * min(disk, 10) + .12 * log2(1 + x["threads"])
    elif usage == "Office & study":
        value = min(cpu, 7) + min(ram, 4) + .5 * min(disk, 9) - 2 * x["spend"]
    elif usage == "Video editing":
        value = .8 * cpu + .6 * gpu + .9 * min(ram, 6) + .7 * min(disk, 11)
    else:
        value = gpu + .55 * cpu + .65 * log2(x["vram"]) + .5 * min(ram, 5) + .2 * min(disk, 10)
    return value + .04 * x["stock"] + .06 * x["nvme"] - .4 * x["spend"] - .04 * x["stores"]


def encode(result):
    """Freeze prices and component identifiers separately from predictor inputs."""
    usage, budget = result["usage"], result["budget"]
    for parts in result["candidates"]:
        x = features(parts, usage, budget)
        offers = {k: [p.offer["model"], p.offer.get("brand", ""), p.price,
                      p.offer["condition"], p.offer["availability"], p.offer["store"],
                      p.offer.get("observed_utc", ""), p.offer["product_url"]]
                  for k, p in sorted(parts.items())}
        key = hashlib.sha256(json.dumps(offers, sort_keys=True).encode()).hexdigest()[:20]
        yield dict(id=key, hardware=[v[0] for v in offers.values()], offers=offers,
                   cost=cost(parts), x=x, proxy=proxy(x, usage),
                   rules=sum(p.utility for p in parts.values()),
                   assisted=sum(p.utility + p.bonus for p in parts.values()),
                   a=identity(parts) == identity(result["baseline"]),
                   b=identity(parts) == identity(result["assisted"]))


def review_subset(rows):
    """Retain controls, then maximize differences across performance, capacity and price."""
    keys = ("cpu", "gpu", "ram", "storage", "spend", "vram")
    spans = {k: max(r["x"][k] for r in rows) - min(r["x"][k] for r in rows) or 1 for k in keys}
    selected = [r for r in rows if r["a"] or r["b"]]
    while len(selected) < 5:
        remaining = [r for r in rows if r not in selected]
        if not remaining:
            break
        def distance(r):
            return min(sum(abs(r["x"][k] - s["x"][k]) / spans[k] for k in keys) for s in selected)
        selected.append(max(remaining, key=distance))
    return selected


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    advisors = {k: v.loader() for k, v in CATEGORIES.items()}
    with PILOT.open(encoding="utf-8") as f:
        pilot = {(r["usage"], int(r["budget_pkr"])): r["scenario"] for r in csv.DictReader(f)}
    groups = []
    for i, usage in enumerate(USAGES):
        budgets = sorted(set(range(70000, 500001, 10000)) | {b for u, b in pilot if u == usage})
        for budget in budgets:
            for used in (True, False):
                sid = pilot.get((usage, budget))
                if sid and not used:
                    continue
                result = recommend_build(advisors, budget, usage, reserve=None, allow_used=used,
                                         include_candidates=True)
                if not result["parts"]:
                    continue
                rows = list(encode(result))
                if len(rows) < 2:
                    continue
                if sid:
                    rows = review_subset(rows)
                groups.append(dict(scenario=sid or f"{i}-{budget}-{int(used)}", pilot=bool(sid),
                                   budget=budget, usage=usage, used=used, reserve=result["reserve"],
                                   rows=rows))
        print(usage, len(groups), "groups so far", flush=True)
    target = OUT / "groups.jsonl"
    temp = target.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        for group in groups:
            f.write(json.dumps(group, separators=(",", ":")) + "\n")
    temp.replace(target)


if __name__ == "__main__":
    generate()
