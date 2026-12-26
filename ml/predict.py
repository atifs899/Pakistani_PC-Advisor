"""Estimate a price from a trusted local model artifact."""
import argparse
import math

import joblib
import sklearn

from ml.components import COMPONENTS
from ml.ram_hybrid import supported
from ml.train import MODELS


class UnknownModel(ValueError):
    """The component is absent from the trained feature catalog."""


def load_predictor(component, folder=MODELS):
    """Load once for a batch of estimates or a recommendation session."""
    spec = COMPONENTS[component]
    bundle = joblib.load(folder / f"{component}_model.joblib")
    meta = bundle["metadata"]
    if (meta["component"] != component or meta["sklearn"] != sklearn.__version__
            or tuple(meta["features"]) != spec.numeric + spec.categorical):
        raise ValueError("Incompatible model. Retrain with the current feature schema.")
    if component in {"ssd_series", "ssd_brand"}:
        from ml.ssd_hybrid import routes
        from preprocessing.ssd import parse
        supported_brands, supported_lines = routes(bundle["catalog"])

    brands = supported(bundle["catalog"]) if component == "ram_brand" else None

    def predict(name, *, features=None):
        """Return positive whole PKR for supported features or raise UnknownModel on missing coverage."""
        if component in {"ssd_series", "ssd_brand"}:
            drive = parse(name)
            if (not drive or (component == "ssd_series" and (drive["brand"], drive["series"]) not in supported_lines)
                    or (component == "ssd_brand" and drive["brand"] not in supported_brands)):
                raise UnknownModel("Insufficient SSD price history for this group")
        if brands is not None and name.partition(" | ")[0] not in brands:
            raise UnknownModel("Insufficient RAM families for this brand")
        if features is None:
            features = bundle["catalog"].get(spec.normalize(name))
            if features is None:
                raise UnknownModel(f"No exact trained catalog match for {name!r}")
        price = float(bundle["pipeline"].predict(spec.matrix([features]))[0])
        if not math.isfinite(price) or price <= 0:
            raise ValueError("Estimate outside usable price range")
        return round(price)

    # Older CPU artifacts predate percentage metrics.
    metrics = meta.get("metrics", {}).get("family", {}).get(meta.get("winner"), {})
    predict.family_mape_pct = metrics.get("mape_pct")
    return predict


def predict_price(component, name, *, features=None, folder=MODELS):
    """Load one component predictor for a single estimate. Reuse load_predictor for batches."""
    return load_predictor(component, folder)(name, features=features)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=COMPONENTS)
    parser.add_argument("name")
    args = parser.parse_args()
    try:
        print(f"Estimated price PKR {predict_price(args.component, args.name):,}")
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))
