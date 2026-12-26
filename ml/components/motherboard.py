"""Board pricing with all variants of a chipset held out together."""
from ml.base import Component
from preprocessing.motherboard import normalize, parse
from preprocessing.training import PROCESSED, read


def family(name):
    """Hold out an entire chipset across board brands and product lines."""
    return parse(name)["chipset"]


def load():
    """Validate board identities and derive chipset features for price estimation."""
    rows = read(PROCESSED / "motherboard_training.csv")
    for row in rows:
        spec = parse(row["model"])
        if (not spec or row["exclusion"] or int(row["stores"]) < 1
                or any(str(value) != row[key] for key, value in spec.items())):
            raise ValueError(f"Invalid motherboard record: {row['model']}")
        chip = row["chipset"]
        row["tier"] = chip[0]
        row["generation"] = int(chip[1])
        row["extreme"] = int(chip.endswith("E"))
        row["market_price_pkr"] = float(row["market_price_pkr"])
    return rows


BOARD = Component("motherboard", ("generation", "wireless", "compact", "extreme"),
                  ("brand", "series", "socket", "ddr", "tier", "chipset"),
                  load, normalize, family, log_candidates=True)
