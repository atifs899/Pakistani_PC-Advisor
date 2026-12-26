"""Produce one market-price target per CPU, independent of shopping ranks."""
import csv
from collections import Counter, defaultdict
from statistics import median

from preprocessing.specs import DATA, EXTERNAL, specs

VERSION = "4.5.0"
PROCESSED = DATA / "processed"


def read(path):
    """Read UTF-8 CSV rows as dictionaries, accepting a byte-order mark."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def integrate(listings, scores, hardware):
    """Match CPU prices, benchmark runs and hardware features while recording exclusions."""
    groups = defaultdict(list)
    for row in listings:
        if row["model"]:
            groups[row["model"]].append(row)
    benchmarks = {}
    for entry in scores:
        if entry["version"] == VERSION:
            if entry["model"] in benchmarks:
                raise ValueError("Duplicate model in benchmark release")
            benchmarks[entry["model"]] = entry

    for key, rows in sorted(groups.items()):
        by_store = defaultdict(list)
        confirmed = set()
        for row in rows:
            if row["status"] == "exclude" or row["condition"] == "used":
                continue
            if set(filter(None, row["flags"].split("|"))) - {"verify_stock"}:
                continue
            by_store[row["store"]].append(int(row["price_pkr"]))
            if row["availability"] == "in_stock":
                confirmed.add(row["store"])
        prices = [median(values) for values in by_store.values()]
        bench = benchmarks.get(key, {})
        reasons = []
        if not prices:
            reasons.append("no_eligible_price")
        if not bench:
            reasons.append("missing_benchmark")
        elif int(bench["samples"]) < 3:
            reasons.append("few_runs")
        if key not in hardware:
            reasons.append("missing_specs")
        yield dict(model=key, **hardware.get(key, {}), blender_version=VERSION,
                   blender_score=bench.get("blender_score", ""), runs=bench.get("samples", ""),
                   stores=len(prices), confirmed_stores=len(confirmed),
                   market_price_pkr=median(prices) if prices else "",
                   exclusion="|".join(reasons))


def main():
    """Write all CPU coverage records and the smaller table eligible for training."""
    rows = read(PROCESSED / "cpu_audit.csv")
    scores = read(EXTERNAL / "blender_scores.csv")
    hardware = specs({r["model"] for r in rows if r["model"]})
    coverage = list(integrate(rows, scores, hardware))
    training = [r for r in coverage if not r["exclusion"]]
    if not training:
        raise ValueError("No eligible rows. Check benchmark version and source files.")
    fields = list(training[0])
    for filename, records in [("cpu_coverage", coverage), ("cpu_training", training)]:
        if filename == "cpu_training":
            fields = ["model", "cores", "threads", "boost_ghz", "socket", "release_year",
                      "blender_score", "market_price_pkr"]
        with (PROCESSED / f"{filename}.csv").open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)
    print(Counter(r["exclusion"] or "included" for r in coverage))
    print(f"{len(training)} training rows, {sum(r['stores'] == 1 for r in training)} single-store,"
          f" {sum(not r['confirmed_stores'] for r in training)} without explicit stock")


if __name__ == "__main__":
    main()
