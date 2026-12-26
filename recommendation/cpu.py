"""Rank CPU offers by displayed PKR price using the title-derived model."""

import argparse
import json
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
        """Break price ties by stock evidence, store and URL for stable rankings."""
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


def display(result):
    """Print estimate, compatibility and available offers for the CPU command."""
    estimate = result["predicted_pkr"]
    price = f"PKR {estimate:,}" if estimate else "unavailable"
    print(f'{result["model"]} | Estimated price {price} | Socket {result["socket"] or "unknown"}')
    if result["budget_pkr"]:
        print(f'Budget PKR {result["budget_pkr"]:,}')
    print("Snapshot prices. Confirm stock, condition and checkout costs with the store.")
    sections = [("exact", "Cheapest exact offers")]
    if result["blender_score"]:
        print("Blender rendering scores. Verify motherboard and BIOS support before buying.")
        sections.append(("similar", "Similar alternatives (+/-10%)"))
        if result["value_cap_pkr"]:
            sections.append(("value", f'Best value alternatives up to PKR {result["value_cap_pkr"]:,}'))
    else:
        print("Insufficient comparable benchmark data for alternatives.")
    for key, title in sections:
        print(f"\n{title}")
        if not result[key]:
            print("No qualifying offers")
        for item in result[key]:
            print(f'{item["rank"]}. {item["model"]} | PKR {item["price_pkr"]:,} | {item["store"]}')
            details = []
            gap = item.get("below_estimate_pkr")
            if gap is not None:
                direction = "below" if gap > 0 else "above"
                details.append(f"PKR {abs(gap):,} {direction} estimate" if gap else "At estimate")
            if "performance_change_pct" in item:
                details.append(f'{item["performance_change_pct"]:+.1f}% vs selected CPU')
            if "score_per_1000_pkr" in item:
                details.append(f'{item["score_per_1000_pkr"]:.2f} points per PKR 1,000')
            if details:
                print("   " + " | ".join(details))
            print(f'   {item["availability"]} | condition {item["condition"]} | '
                  f'packaging {item["packaging"]} | {item["observed_utc"]} {item["flags"]}')
            print(f'   {item["product_url"]}')


def main():
    """Run one CPU comparison with optional budget and URL exclusions."""
    from recommendation.engine import CpuAdvisor

    parser = argparse.ArgumentParser(description="Compare CPU prices and same-socket alternatives.")
    parser.add_argument("cpu", help='Example: "Ryzen 5 5600"')
    parser.add_argument("--skip", action="append", default=[], help="Unavailable product URL, repeatable")
    parser.add_argument("--budget", type=int, help="Maximum price for every offer in PKR")
    parser.add_argument("--json", action="store_true", help="Print machine-readable results")
    args = parser.parse_args()
    try:
        result = CpuAdvisor.load().recommend(args.cpu, budget=args.budget, unavailable=args.skip)
    except (FileNotFoundError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        display(result)


if __name__ == "__main__":
    main()
