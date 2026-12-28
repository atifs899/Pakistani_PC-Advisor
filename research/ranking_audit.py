"""Offline Phase 9.0 audit. Run from the project root with python -m research.ranking_audit."""
import csv
from bisect import bisect_right
from collections import Counter
from pathlib import Path
from time import perf_counter

from recommendation.build import MEMORY, USAGES, candidates, recommend_build
from recommendation.motherboard import supports
from ui.catalog import CATEGORIES


def platform_costs(pools):
    """Count CPU/board/RAM model triples at each price under the builder's checks."""
    ram = {}
    for r in pools["ram"]:
        ram.setdefault(r.specs["ddr"], Counter())[r.price] += 1
    costs = Counter()
    for cpu in pools["cpu"]:
        for board in pools["motherboard"]:
            ddr = board.specs["ddr"]
            if ddr in MEMORY[cpu.specs["socket"]] and supports(board.specs, cpu.specs, ddr):
                for price, count in ram.get(ddr, {}).items():
                    costs[cpu.price + board.price + price] += count
    return costs


def pair_prices(pools, minimum=0):
    """Keep equal-price alternatives. The optimizer normally prunes these."""
    return sorted(s.price + (g.price if g else 0)
                  for s in pools["ssd"] if int(s.specs["capacity_gb"]) >= minimum
                  for g in pools.get("gpu", [None]))


def count_builds(costs, prices, limit):
    return sum(n * bisect_right(prices, limit - price)
               for price, n in costs.items() if price <= limit)


def signature(parts):
    return " / ".join(parts[k].offer["model"] for k in sorted(parts))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check(result):
    parts = result["parts"]
    if not parts:
        assert result["minimum"] > result["budget"]
        return
    assert result["subtotal"] + result["reserve"] <= result["budget"]
    assert result["subtotal"] <= result["baseline_subtotal"]
    assert supports(parts["motherboard"].specs, parts["cpu"].specs, parts["ram"].specs["ddr"])


def main():
    output = Path("output/ranking-audit")
    output.mkdir(parents=True, exist_ok=True)
    advisors = {k: v.loader() for k, v in CATEGORIES.items()}
    rows, coverage = [], []
    for used in (True, False):
        for usage, profile in USAGES.items():
            pools = {k: list(candidates(k, a, profile, (), used)) for k, a in advisors.items()
                     if k != "gpu" or profile.min_vram}
            for k, items in pools.items():
                coverage.append(dict(usage=usage, used_allowed=used, kind=k, models=len(items),
                                     estimates=sum(bool(i.estimate) for i in items),
                                     unknown_condition=sum(i.offer["condition"] == "unknown" for i in items),
                                     confirmed_stock=sum(i.offer["availability"] == "in_stock" for i in items),
                                     bonus_positive=sum(i.bonus > 0 for i in items)))
            costs = platform_costs(pools)
            prices = pair_prices(pools)
            preferred = pair_prices(pools, profile.preferred_storage) if profile.preferred_storage else []
            start = perf_counter()
            for budget in range(50000, 500001, 5000):
                base, assisted = [recommend_build(advisors, budget, usage, reserve=None,
                                                 allow_used=used, use_ml=flag) for flag in (False, True)]
                for result in (base, assisted):
                    check(result)
                assert base["subtotal"] == assisted["baseline_subtotal"]
                limit = budget - base["reserve"]
                eligible = count_builds(costs, prices, limit)
                upgraded = count_builds(costs, preferred, limit)
                assert bool(eligible) == bool(base["parts"]) == bool(assisted["parts"])
                if upgraded:
                    assert all(int(x["parts"]["ssd"].specs["capacity_gb"]) >= profile.preferred_storage
                               for x in (base, assisted))
                rows.append(dict(usage=usage, used_allowed=used, budget=budget, reserve=base["reserve"],
                                 minimum=base["minimum"], eligible=eligible, after_preference=upgraded or eligible,
                                 under_baseline=count_builds(costs, preferred if upgraded else prices, base["subtotal"]),
                                 baseline_cost=base["subtotal"], assisted_cost=assisted["subtotal"],
                                 changed="|".join(assisted["changed"]), utility_delta=assisted["performance_delta"],
                                 baseline=signature(base["parts"]), assisted=signature(assisted["parts"])))
            group = [r for r in rows if r["usage"] == usage and r["used_allowed"] == used]
            valid = [r for r in group if r["eligible"]]
            print(usage, used, "floor", group[0]["minimum"], "feasible", len(valid),
                  "changed", sum(bool(r["changed"]) for r in valid),
                  "grid seconds", round(perf_counter() - start, 2), flush=True)
    write_csv(output / "scenarios.csv", rows)
    write_csv(output / "coverage.csv", coverage)


if __name__ == "__main__":
    main()
