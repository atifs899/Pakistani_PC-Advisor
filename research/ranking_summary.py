"""Summarize the last offline ranking audit and propose a balanced pilot."""
import csv
from pathlib import Path

from research.ranking_audit import write_csv


# Budgets in thousands of PKR. Include close calls and different spending bands.
PILOT = {"Gaming": [135, 200, 300, 420], "Programming": [105, 130, 170, 250],
         "Office & study": [95, 105, 115, 130], "Video editing": [180, 220, 300, 450],
         "3D rendering": [180, 240, 320, 480]}


def main():
    folder = Path("output/ranking-audit")
    with (folder / "scenarios.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    summary, pilot = [], []
    for usage, budgets in PILOT.items():
        for used in ("True", "False"):
            grid = [r for r in rows if r["usage"] == usage and r["used_allowed"] == used]
            valid = [r for r in grid if r["baseline"]]
            changed = [r for r in valid if r["changed"]]
            summary.append(dict(usage=usage, used_allowed=used, tested=len(grid), feasible=len(valid),
                                five_options=sum(int(r["after_preference"]) >= 5 for r in valid),
                                five_under_baseline=sum(int(r["under_baseline"]) >= 5 for r in valid),
                                distinct_baselines=len({r["baseline"] for r in valid}),
                                changed=len(changed),
                                cheaper=sum(int(r["assisted_cost"]) < int(r["baseline_cost"]) for r in changed),
                                lower_utility=sum(float(r["utility_delta"]) < 0 for r in changed)))
            if used == "True":
                for r in grid:
                    if int(r["budget"]) // 1000 in budgets:
                        pilot.append(dict(scenario=f"S{len(pilot)+1:03}", usage=usage,
                                          budget_pkr=r["budget"], reserve_pkr=r["reserve"],
                                          used_allowed=used, options_under_baseline=r["under_baseline"],
                                          needs_revision=int(r["under_baseline"]) < 5))
    write_csv(folder / "summary.csv", summary)
    write_csv(folder / "pilot.csv", pilot)


if __name__ == "__main__":
    main()
