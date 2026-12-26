"""Route predictions using evidence available in each training fold."""
from collections import defaultdict, Counter

import numpy as np

from ml.components.ssd import DRIVES, family
from ml.ram_hybrid import validation
from ml.train import train
from preprocessing.ssd import parse


def routes(names, held_out=None):
    """Derive supported brands and series from the families available for fitting."""
    brands, lines = defaultdict(set), defaultdict(set)
    for name in names:
        group = family(name)
        if group == held_out:
            continue
        spec = parse(name)
        brands[spec["brand"]].add(group)
        lines[spec["brand"], spec["series"]].add(group)
    return ({brand for brand, groups in brands.items() if len(groups) >= 3},
            {line for line, groups in lines.items() if len(groups) >= 2})


def tier(name, support):
    """Prefer a supported series, then a supported brand, then the general SSD fit."""
    brands, lines = support
    spec = parse(name)
    if (spec["brand"], spec["series"]) in lines:
        return "ssd_series"
    if spec["brand"] in brands:
        return "ssd_brand"
    return "ssd"


def compare():
    """Verify shared targets and compare all SSD routes on the same held-out families."""
    runs = {spec.name: validation(spec.name) for spec in DRIVES}
    base = runs["ssd"]
    if any(run.keys() != base.keys() for run in runs.values()):
        raise ValueError("Rebuild all SSD models from one snapshot")
    folds = {group: routes(base, group) for group in {r[0] for r in base.values()}}
    errors = defaultdict(list)
    choices = Counter()
    for name, (group, price, _) in base.items():
        choice = tier(name, folds[group])
        choices[choice] += 1
        for method, run in runs.items():
            if run[name][:2] != (group, price):
                raise ValueError("SSD targets or holdouts differ")
            gap = abs(run[name][2] - price)
            errors[method].append((gap, 100 * gap / price))
            if method == choice:
                errors["hybrid"].append(errors[method][-1])
    for method, pairs in errors.items():
        mae, mape = np.mean(pairs, axis=0)
        print(f"{method}: MAE {mae:,.0f} PKR, MAPE {mape:.2f}%")
    print(choices)


if __name__ == "__main__":
    for component in DRIVES:
        train(component)
    compare()
