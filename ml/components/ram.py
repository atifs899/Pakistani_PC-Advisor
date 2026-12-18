"""Memory price features and validation groups."""
from math import log2

from ml.base import Component
from preprocessing.ram import profile, ram_model
from preprocessing.training import PROCESSED, read


def family(name):
    # Keep layouts, timings and form factors of the same capacity and rate together.
    return " ".join(name.split()[:3])


def load():
    rows = read(PROCESSED / "ram_training.csv")
    for row in rows:
        specs = profile(row["model"])
        if (not specs or row["exclusion"] or int(row["stores"]) < 1
                or any(str(value) != row[key] for key, value in specs.items())):
            raise ValueError(f"Invalid RAM training record: {row['model']}")
        row["log_capacity"] = log2(specs["capacity_gb"])
        row["market_price_pkr"] = float(row["market_price_pkr"])
    return rows


RAM = Component("ram", ("capacity_gb", "log_capacity", "speed_mt"),
                ("ddr", "form_factor", "modules", "latency"),
                load, ram_model, family, log_candidates=True)
