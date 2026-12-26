"""Memory price features and validation groups."""
from math import log2

from ml.base import Component
from preprocessing.ram import profile, ram_model
from preprocessing.training import PROCESSED, read


def family(name):
    """Group kits by DDR generation, capacity and transfer rate regardless of layout."""
    return " ".join(name.split()[:3])


def load(branded=False):
    """Check general or branded configuration keys and add log-scaled capacity."""
    filename = "ram_brand_training.csv" if branded else "ram_training.csv"
    rows = read(PROCESSED / filename)
    for row in rows:
        name = row["configuration"] if branded else row["model"]
        specs = profile(name)
        if branded and (not row["brand"] or brand_key(name, row["brand"]) != row["model"]):
            raise ValueError("Invalid brand or configuration")
        if (not specs or row["exclusion"] or int(row["stores"]) < 1
                or any(str(value) != row[key] for key, value in specs.items() if key != "model") or specs["model"] != name):
            raise ValueError(f"Invalid RAM training record: {row['model']}")
        row["log_capacity"] = log2(specs["capacity_gb"])
        row["market_price_pkr"] = float(row["market_price_pkr"])
    return rows


RAM = Component("ram", ("capacity_gb", "log_capacity", "speed_mt"),
                ("ddr", "form_factor", "modules", "latency"),
                load, ram_model, family, log_candidates=True)


def brand_key(name, brand):
    """Namespace a memory configuration by brand for the brand-specific catalog."""
    return f"{brand} | {ram_model(name)}"


def normalize_brand(key):
    """Normalize the configuration portion of a branded RAM key."""
    brand, _, name = key.partition(" | ")
    return brand_key(name, brand)


def brand_family(key):
    """Keep all brands of a configuration family in the same validation fold."""
    return family(key.partition(" | ")[2])


RAM_BRAND = Component("ram_brand", RAM.numeric, RAM.categorical + ("brand",),
                      lambda: load(True), normalize_brand, brand_family, log_candidates=True)
