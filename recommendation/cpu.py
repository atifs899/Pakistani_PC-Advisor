"""Rank CPU offers by displayed PKR price using the title-derived model."""

import argparse
import csv
from collections import defaultdict


def top_three(rows, unavailable=()):
    """Skip links reported unavailable since the most recent snapshot."""
    blocked = set(unavailable)
    groups = defaultdict(list)
    for row in rows:
        if (row["status"] == "exclude" or row["availability"] == "out_of_stock"
                or row["product_url"] in blocked or not row["model"]):
            continue
        groups[row["model"]].append(row)

    def order(row):
        return (int(row["price_pkr"]), row["availability"] != "in_stock",
                row["store"], row["product_url"])

    for cpu in sorted(groups):
        seen = set()
        for row in sorted(groups[cpu], key=order):
            if row["product_url"] in seen:
                continue
            seen.add(row["product_url"])
            yield dict(rank=len(seen), **row)
            if len(seen) == 3:
                break


def main():
    from preprocessing.audit_cpu import DATA, model

    parser = argparse.ArgumentParser(description="Show the cheapest exact CPU matches.")
    parser.add_argument("cpu", help='Example: "Ryzen 5 5600"')
    parser.add_argument("--skip", action="append", default=[], help="Unavailable product URL, repeatable")
    args = parser.parse_args()
    cpu = model(args.cpu)
    if not cpu:
        parser.error("Include the CPU family and model number")
    with (DATA / "processed" / "cpu_audit.csv").open(encoding="utf-8-sig", newline="") as file:
        offers = [r for r in top_three(csv.DictReader(file), args.skip) if r["model"] == cpu]
    if not offers:
        print(f"No eligible offers for {cpu}")
    for r in offers:
        print(f'{r["rank"]}. {cpu} | PKR {int(r["price_pkr"]):,} | {r["store"]} | '
              f'{r["availability"]} | condition {r["condition"]} | packaging {r["packaging"]} | '
              f'{r["observed_utc"]} {r["flags"]}\n{r["product_url"]}')


if __name__ == "__main__":
    main()
