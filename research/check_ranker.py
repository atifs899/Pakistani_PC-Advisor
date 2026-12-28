"""Exercise the fitted ranker on the 910-request audit grid. No quality labels."""
import csv
from time import perf_counter

import numpy as np

from ml.ranking import choices
from ml.ranking_data import OUT
from recommendation.build import USAGES, recommend_build
from recommendation.shortlist import cost, identity
from research.ranking_audit import check
from ui.catalog import CATEGORIES


def main():
    advisors = {k: v.loader() for k, v in CATEGORIES.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    times = []
    with (OUT / "ranker_grid.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["usage", "budget", "allow_used", "candidates", "shown", "rules_cost",
                         "assisted_cost", "ranker_cost", "differs_rules", "differs_assisted", "ms"])
        for usage, profile in USAGES.items():
            for used in (True, False):
                for budget in range(50000, 500001, 5000):
                    start = perf_counter()
                    result = recommend_build(advisors, budget, usage, reserve=None, allow_used=used,
                                             include_candidates=True)
                    check(result)
                    if not result["parts"]:
                        writer.writerow([usage, budget, used, 0, 0, "", "", "", "", "", ""])
                        continue
                    options = choices(result, "learned")
                    elapsed = (perf_counter() - start) * 1000
                    times.append(elapsed)
                    assert 1 <= len(options) <= 3 and len(result["candidates"]) <= 200
                    for option in options:
                        check(option)
                        assert option["method"] == "learned"
                        parts = option["parts"]
                        assert used or all(p.offer["condition"] != "used" for p in parts.values())
                        assert int(parts["ram"].specs["capacity_gb"]) >= profile.min_ram
                        assert int(parts["ssd"].specs["capacity_gb"]) >= profile.min_storage
                        if profile.preferred_storage and int(result["baseline"]["ssd"].specs["capacity_gb"]) >= 512:
                            assert int(parts["ssd"].specs["capacity_gb"]) >= 512
                        if profile.min_vram:
                            assert int(parts["gpu"].specs["vram_gb"]) >= profile.min_vram
                    winner = options[0]["parts"]
                    writer.writerow([usage, budget, used, len(result["candidates"]), len(options),
                                     result["baseline_subtotal"], result["subtotal"], cost(winner),
                                     identity(winner) != identity(result["baseline"]),
                                     identity(winner) != identity(result["assisted"]), round(elapsed, 2)])
            print(usage, len(times), "feasible so far", flush=True)
    print("Median and p95 ms:", np.percentile(times, [50, 95]))


if __name__ == "__main__":
    main()
