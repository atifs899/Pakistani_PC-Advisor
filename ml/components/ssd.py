"""SSD regressors with the same targets and capacity/interface holdouts."""
from math import log2

from ml.base import Component
from preprocessing.ssd import normalize, parse
from preprocessing.training import PROCESSED, read


def family(name):
    """Group drives by capacity and interface across manufacturers."""
    spec = parse(name)
    return f'{spec["capacity_gb"]}GB {spec["interface"]}'


def load():
    """Validate the shared SSD targets and derive log capacity and product line."""
    rows = read(PROCESSED / "ssd_training.csv")
    for row in rows:
        name = row["model"]
        spec = parse(name)
        if (not spec or normalize(name) != name or row["exclusion"] or int(row["stores"]) < 1
                or any(str(spec[k]) != row[k] for k in ("brand", "series", "capacity_gb", "interface"))
                or (spec["form_factor"] or "Unspecified") != row["form_factor"]):
            raise ValueError(f"Invalid SSD training record: {name}")
        row["log_capacity"] = log2(spec["capacity_gb"])
        row["product_line"] = row["brand"] + " " + row["series"]
        row["market_price_pkr"] = float(row["market_price_pkr"])
    return rows


def component(name, extra=()):
    """Extend the common SSD feature set with optional brand or series columns."""
    return Component(name, ("capacity_gb", "log_capacity"),
                     ("interface", "form_factor", "generation") + extra,
                     load, normalize, family, log_candidates=True)


SSD = component("ssd")
SSD_BRAND = component("ssd_brand", ("brand",))
SSD_SERIES = component("ssd_series", ("brand", "product_line"))
DRIVES = (SSD, SSD_BRAND, SSD_SERIES)
