"""Audit the newest active CPU snapshot per store without modifying raw data."""

import csv
import re
from collections import Counter, defaultdict
from statistics import median
from urllib.parse import unquote, urlsplit

from pipeline import HOME
from scrapers.stores.cpu import CATALOGS

DATA = HOME / "data"


def model(text):
    """Extract a canonical CPU name with its variant suffix, or an empty string."""
    text = re.sub(r"[™®]", "", text.upper())
    text = re.sub(r"[-\s‑–]+", " ", text)
    text = re.sub(r"(\dX) 3D\b", r"\g<1>3D", text)
    for pattern, brand in (
        (r"\bRYZEN ?([3579]) (\d{4}[A-Z0-9]*)\b", "Ryzen"),
        (r"\bI([3579]) ?(\d{4,5}[A-Z0-9]*)\b", "Core i"),
        (r"\bULTRA ([579]) (?:(?:DESKTOP )?PROCESSOR )?(\d{3}[A-Z]*\b(?: PLUS)?)", "Core Ultra"),
        (r"\bTHREADRIPPER (PRO) (\d+WX)\b", "Threadripper"),
    ):
        if match := re.search(pattern, text):
            if brand == "Core i":
                return f"Intel Core i{match[1]}-{match[2]}"
            vendor = "Intel" if brand == "Core Ultra" else "AMD"
            return f"{vendor} {brand} {match[1]} {match[2]}"
    return ""


def inspect(row):
    """Derive CPU identity, packaging and review flags from one raw offer."""
    name, url = row["raw_product_name"], urlsplit(row["product_url"])
    slug = unquote(url.path.rstrip("/").split("/")[-1])
    flags = []
    cpu, linked = model(name), model(slug)
    if re.search(r"mini[ -]pc|prebuilt|bundle|combo|gaming pc", name, re.I):
        flags.append("system_or_bundle")
        cpu = ""
    elif not cpu:
        flags.append("unmatched")
    if "Threadripper" in cpu:
        flags.append("workstation")
    if cpu and linked and cpu != linked:
        flags.append("url_model_conflict")
    if row["build_only"].lower() != "false" or re.search(r"build[ -]only", name, re.I):
        flags.append("build_only")
    if row["condition"] == "used" or re.search(r"\b(used|refurbished|pre[- ]owned)\b", name+" "+slug, re.I):
        flags.append("used")
    if row["availability"] != "in_stock":
        flags.append(row["availability"] if row["availability"] == "out_of_stock" else "verify_stock")
    if url.scheme != "https" or url.netloc != urlsplit(CATALOGS[row["store"]].url).netloc:
        flags.append("invalid_url")
    if not row["price_pkr"].isdigit() or int(row["price_pkr"]) <= 0:
        flags.append("invalid_price")
    tray = re.search(r"\b(tray|chip)\b", name, re.I)
    box = re.search(r"\bbox(ed)?\b", name, re.I)
    packaging = "tray" if tray else "box" if box else "unknown"
    if tray and box:
        flags.append("check_packaging")
    return dict(row, model=cpu, url_model=linked, packaging=packaging, flags=flags,
                url_model_mismatch=bool(cpu and linked and cpu != linked),
                condition="used" if "used" in flags else row["condition"])


def audit(raw):
    """Return annotated CPU listings and per-model summaries after duplicate and price checks."""
    rows = [inspect(r) for r in raw]
    groups = defaultdict(list)
    counts = Counter((r["store"], r["product_url"]) for r in rows)
    titles = Counter((r["store"], r["raw_product_name"].casefold()) for r in rows)
    for row in rows:
        if counts[row["store"], row["product_url"]] > 1:
            row["flags"].append("duplicate_url")
        if titles[row["store"], row["raw_product_name"].casefold()] > 1:
            row["flags"].append("duplicate_title")
        if row["model"]:
            groups[row["model"]].append(row)
    summary = []
    for cpu, listings in sorted(groups.items()):
        offers = [r for r in listings if not excluded(r)]
        by_store = defaultdict(list)
        for r in offers:
            by_store[r["store"]].append(int(r["price_pkr"]))
        prices = [median(p) for p in by_store.values()]
        if prices and len(prices) >= 3:
            for r in offers:
                if abs(int(r["price_pkr"]) / median(prices) - 1) > 0.25:
                    r["flags"].append("check_price")
        if len(prices) == 2 and max(prices) > 1.25 * min(prices):
            for r in offers:
                r["flags"].append("price_gap")
        summary.append(dict(model=cpu, listings=len(listings), stores=len(prices),
                            min_pkr=min((int(r["price_pkr"]) for r in offers), default=""),
                            max_pkr=max((int(r["price_pkr"]) for r in offers), default=""),
                            in_stock_stores=len({r["store"] for r in offers if r["availability"] == "in_stock"})))
    for r in rows:
        if excluded(r):
            r["status"] = "exclude"
        elif set(r["flags"]) - {"used"}:
            r["status"] = "review"
        else:
            r["status"] = "candidate"
        r["flags"] = "|".join(r["flags"])
    return rows, summary


def excluded(row):
    """Identify hard exclusions before serializing the list of audit flags."""
    return bool(set(row["flags"]) & {
        "build_only", "system_or_bundle", "workstation", "out_of_stock",
        "invalid_url", "invalid_price", "unmatched", "duplicate_url",
    })


def latest(folder):
    """Yield rows from the newest CPU file per active store with snapshot provenance."""
    for store in CATALOGS:
        path = max(folder.glob(f"{store}_cpu_*.csv"), default=None)
        if not path:
            raise FileNotFoundError(f"missing snapshot for {store}")
        with path.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                if row["store"] != store:
                    raise ValueError(f"store mismatch in {path}")
                yield dict(row, snapshot=path.name)


def main():
    """Write the CPU audit, per-model statistics and top three offers per model."""
    from recommendation.cpu import top_three

    rows, summary = audit(latest(DATA / "raw"))
    folder = DATA / "processed"
    folder.mkdir(exist_ok=True)
    for name, records in (("cpu_audit", rows), ("cpu_models", summary),
                          ("cpu_top_three", list(top_three(rows)))):
        with (folder / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as file:
            fields = list(records[0]) if records else ["rank", *rows[0]]
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
    print(f"{len(rows)} listings, {len(summary)} model labels")
    print(Counter(f for row in rows for f in row["flags"].split("|") if f))


if __name__ == "__main__":
    main()
