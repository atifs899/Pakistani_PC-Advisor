"""Shared audit and CSV handling for retailer snapshots."""
from collections import Counter
import csv
import re
from urllib.parse import urlsplit

from preprocessing.training import PROCESSED, read


def inspect_listing(row, catalogs, normalize, conflict=None):
    """Preserve the retailer URL and flag conflicts with the title-derived identity."""
    name = row["raw_product_name"]
    key = normalize(name)
    flags = []
    if not key:
        flags.append("unresolved")
    if row["availability"] == "out_of_stock":
        flags.append("out_of_stock")
    if row["build_only"].lower() != "false":
        flags.append("build_only")
    url = urlsplit(row["product_url"])
    if url.scheme != "https" or url.netloc != urlsplit(catalogs[row["store"]].url).netloc:
        flags.append("invalid_link")
    if not row["price_pkr"].isdigit() or int(row["price_pkr"]) <= 0:
        flags.append("invalid_price")
    excluded = bool(flags)
    condition = row["condition"]
    if re.search(r"\b(used|refurbished|open[ -]box|pre[ -]owned)\b", name + " " + url.path, re.I):
        condition = "used"
    if row["availability"] not in {"in_stock", "out_of_stock"}:
        flags.append("verify_stock")
    slug_model = normalize(url.path.split("/")[-2 if url.path.endswith("/") else -1].replace("-", " "))
    if key and slug_model and (conflict(key, slug_model) if conflict else key != slug_model):
        flags.append("url_model_conflict")
    return dict(row, model=key, condition=condition, flags="|".join(flags),
                status="exclude" if excluded else "review" if flags else "candidate")


def audit_latest(component, catalogs, normalize, conflict=None):
    """Read each configured store's newest snapshot and verify the retailer on every row."""
    audit = []
    for store in catalogs:
        file = max((PROCESSED.parent / "raw").glob(f"{store}_{component}_*.csv"), default=None)
        if not file:
            raise FileNotFoundError(f"Missing {component} snapshot for {store}")
        for row in read(file):
            if row["store"] != store:
                raise ValueError(f"Unexpected retailer in {file}")
            audit.append(inspect_listing(dict(row, snapshot=file.name), catalogs, normalize, conflict))
    return audit


def write_tables(component, audit, coverage, *, include_audit=True):
    """Persist coverage and eligible targets, optionally sharing an existing audit."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    training = [r for r in coverage if not r["exclusion"]]
    for name, records in (("audit", audit), ("coverage", coverage), ("training", training)):
        if name == "audit" and not include_audit:
            continue
        if not records:
            raise ValueError(f"Empty {component} {name}")
        with (PROCESSED / f"{component}_{name}.csv").open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        print(name, len(records))
    print(Counter(r["exclusion"] for r in coverage))
