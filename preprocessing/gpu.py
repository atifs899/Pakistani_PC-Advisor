"""Audit GPU listings and build one row per chip and memory capacity."""
from collections import Counter, defaultdict
import csv
import re
from statistics import median
from urllib.parse import urlsplit

from preprocessing.gpu_scores import chip_name, EXTERNAL
from preprocessing.training import PROCESSED, VERSION, read
from scrapers.gpu import GPU_CATALOGS


def gpu_model(title):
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
    name = row["raw_product_name"]
    key = gpu_model(name)
    flags = []
    if not key:
        flags.append("unresolved")
    if row["availability"] == "out_of_stock":
        flags.append("out_of_stock")
    if row["build_only"].lower() != "false":
        flags.append("build_only")
    url = urlsplit(row["product_url"])
    if url.scheme != "https" or url.netloc != urlsplit(GPU_CATALOGS[row["store"]].url).netloc:
        flags.append("invalid_link")
    if not row["price_pkr"].isdigit() or int(row["price_pkr"]) <= 0:
        flags.append("invalid_price")
    excluded = bool(flags)
    condition = row["condition"]
    if re.search(r"\b(used|refurbished|open[ -]box|pre[ -]owned)\b", name + " " + url.path, re.I):
        condition = "used"
    if row["availability"] not in {"in_stock", "out_of_stock"}:
        flags.append("verify_stock")
    slug_model = gpu_model(url.path.split("/")[-2 if url.path.endswith("/") else -1].replace("-", " "))
    if key and slug_model and key != slug_model:
        flags.append("url_model_conflict")
    return dict(row, model=key, condition=condition, flags="|".join(flags),
                status="exclude" if excluded else "review" if flags else "candidate")


def integrate(rows, scores):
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
    audit = []
    for store in GPU_CATALOGS:
        file = max((PROCESSED.parent / "raw").glob(f"{store}_gpu_*.csv"), default=None)
        if not file:
            raise FileNotFoundError(f"Missing GPU snapshot for {store}")
        for row in read(file):
            if row["store"] != store:
                raise ValueError(f"Unexpected retailer in {file}")
            audit.append(inspect(dict(row, snapshot=file.name)))
    coverage = list(integrate(audit, read(EXTERNAL / "gpu_scores.csv")))
    training = [r for r in coverage if not r["exclusion"]]
    for name, records in (("audit", audit), ("coverage", coverage), ("training", training)):
        if not records:
            raise ValueError(f"Empty GPU {name}")
        with (PROCESSED / f"gpu_{name}.csv").open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        print(name, len(records))
    print(Counter(r["exclusion"] for r in coverage))


if __name__ == "__main__":
    main()
