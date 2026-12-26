"""Compare both regressors on the same held-out brand prices."""
from collections import defaultdict
import json

import numpy as np

from ml.components.ram import brand_family
from ml.train import MODELS
from preprocessing.training import read

MIN_FAMILIES = 3


def supported(keys, held_out=None):
    """Find brands with enough distinct configuration families outside the held-out group."""
    groups = defaultdict(set)
    for key in keys:
        group = brand_family(key)
        if group != held_out:
            groups[key.partition(" | ")[0]].add(group)
    return {brand for brand, families in groups.items() if len(families) >= MIN_FAMILIES}


def validation(component):
    """Index the selected model's held-out predictions and observed targets by product."""
    meta = json.loads((MODELS / f"{component}_model.json").read_text(encoding="utf-8"))
    rows = read(MODELS / f"{component}_validation.csv")
    return {r["model"]: (r["family"], float(r["market_price_pkr"]),
                         float(r["family_" + meta["winner"]])) for r in rows}


def compare():
    """Compare general, branded and routed predictions on the same brand prices."""
    general = validation("ram")
    branded = validation("ram_brand")
    values = []
    for key, (group, price, prediction) in branded.items():
        brand, _, configuration = key.partition(" | ")
        baseline_group, _, baseline = general[configuration]
        if group != baseline_group:
            raise ValueError("Inconsistent RAM holdouts")
        hybrid = prediction if brand in supported(branded, group) else baseline
        values.append((price, baseline, prediction, hybrid))
    actual, *estimates = np.array(values).T
    for method, estimate in zip(("general", "brand", "hybrid"), estimates):
        errors = np.abs(actual - estimate)
        print(f"{method}: MAE {errors.mean():,.0f} PKR, MAPE {100 * (errors / actual).mean():.2f}%")


if __name__ == "__main__":
    compare()
