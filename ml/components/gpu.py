"""Discrete GPU feature and validation definitions."""
import re

from ml.base import Component
from preprocessing.gpu import gpu_model
from preprocessing.training import PROCESSED, VERSION, read


def family(name):
    """Group variants and VRAM sizes by the base graphics chip number."""
    # Keep Ti, Super, XT and VRAM variants of each base number in one fold.
    return re.match(r"^(?:RTX|GTX|RX|ARC) [AB]?\d+", name)[0]


def load():
    """Check benchmark coverage and derive generation features for GPU regression."""
    rows = read(PROCESSED / "gpu_training.csv")
    for row in rows:
        if (gpu_model(row["model"]) != row["model"] or row["exclusion"]
                or row["blender_version"] != VERSION or int(row["runs"]) < 3):
            raise ValueError(f"Invalid GPU training record: {row['model']}")
        number = int(re.search(r"\d+", row["chip"])[0])
        row["generation"] = number // 1000
        row["market_price_pkr"] = float(row["market_price_pkr"])
    return rows


GPU = Component("gpu", ("blender_score", "vram_gb", "generation"), ("series",),
                load, gpu_model, family, log_candidates=True)
