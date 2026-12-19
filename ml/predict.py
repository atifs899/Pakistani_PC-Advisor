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
    brands = supported(bundle["catalog"]) if component == "ram_brand" else None

    def predict(name, *, features=None):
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

    return predict


def predict_price(component, name, *, features=None, folder=MODELS):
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
