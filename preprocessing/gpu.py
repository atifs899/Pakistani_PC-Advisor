"""Audit GPU listings and build one row per chip and memory capacity."""
from collections import defaultdict
import re
from statistics import median


from preprocessing.listings import audit_latest, inspect_listing, write_tables
from preprocessing.gpu_scores import chip_name, EXTERNAL
from preprocessing.training import VERSION, read
from scrapers.gpu import GPU_CATALOGS


def gpu_model(title):
    """Build a chip and VRAM key only when a desktop listing has one unambiguous capacity."""
    chip = chip_name(title)
    if not chip or re.search(r"\b(bundle|prebuilt|laptop|holder|bracket|gaming pc|waterblock)\b", title, re.I):
        return ""
    sizes = set(re.findall(r"(?<![\w.])(\d{1,2})\s*GB\b", title.upper()))
    if not sizes:
        sizes = set(re.findall(r"(?<![\w.-])(\d{1,2})G\b", title.upper()))
    if len(sizes) != 1 or "0" in sizes:
        return ""
    return f"{chip} {sizes.pop()}GB"


def inspect(row):
    """Apply the common listing checks with GPU-specific normalization."""
    return inspect_listing(row, GPU_CATALOGS, gpu_model)


def integrate(rows, scores):
    """Join chip benchmarks to per-capacity targets and retain exclusion reasons."""
    index = {r["chip"]: r for r in scores if r["blender_version"] == VERSION}
    groups = defaultdict(list)
    for row in rows:
        if row["model"]:
            groups[row["model"]].append(row)
    for key, listings in sorted(groups.items()):
        chip, size = key.rsplit(" ", 1)
        score = index.get(chip, {})
        stores = defaultdict(list)
        for item in listings:
            if item["status"] == "exclude" or item["condition"] == "used" or "url_model_conflict" in item["flags"]:
                continue
            stores[item["store"]].append(int(item["price_pkr"]))
        prices = [median(values) for values in stores.values()]
        reasons = []
        if not prices:
            reasons.append("no_eligible_price")
        if int(score.get("runs", 0)) < 3:
            reasons.append("insufficient_runs")
        yield dict(model=key, chip=chip, vram_gb=int(size[:-2]), series=chip.split()[0],
                   blender_score=score.get("blender_score", ""), backend=score.get("backend", ""),
                   runs=score.get("runs", 0), blender_version=VERSION, stores=len(stores),
                   market_price_pkr=median(prices) if prices else "", exclusion="|".join(reasons))


def main():
    """Audit graphics card snapshots and write coverage and training tables."""
    audit = audit_latest("gpu", GPU_CATALOGS, gpu_model)
    write_tables("gpu", audit, list(integrate(audit, read(EXTERNAL / "gpu_scores.csv"))))


if __name__ == "__main__":
    main()
