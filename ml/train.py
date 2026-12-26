"""Evaluate, refit and save a component model and its validation results."""
import argparse
import csv
import hashlib
import json

import joblib
import numpy as np
import sklearn

from ml.base import candidates
from ml.components import COMPONENTS
from ml.evaluate import evaluate
from pipeline import HOME

MODELS = HOME / "models"


def train(component, folder=MODELS):
    """Validate candidates, refit the winner and verify serialization before replacing the bundle."""
    rows = component.load_rows()
    winner, metrics, predictions = evaluate(component, rows)
    if metrics["family"][winner]["mae"] >= metrics["family"]["median"]["mae"]:
        raise ValueError("No regressor improves on the family-holdout median baseline")
    X = component.matrix(rows)
    y = [r["market_price_pkr"] for r in rows]
    estimator = candidates(component)[winner].fit(X, y)
    schema = component.numeric + component.categorical
    catalog = {r["model"]: {k: r[k] for k in schema} for r in rows}
    metadata = {
        "component": component.name, "winner": winner, "features": schema,
        "models": len(rows), "families": len({component.family(k) for k in catalog}),
        "sklearn": sklearn.__version__, "numpy": np.__version__, "joblib": joblib.__version__,
        "data_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        "metrics": metrics,
    }
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / f"{component.name}_model.joblib"
    temp = path.with_suffix(".tmp")
    joblib.dump(dict(metadata=metadata, pipeline=estimator, catalog=catalog), temp, compress=3)
    restored = joblib.load(temp)
    np.testing.assert_allclose(restored["pipeline"].predict(X), estimator.predict(X))
    temp.replace(path)
    path.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    with (folder / f"{component.name}_validation.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        columns = {f"{mode}_{name}": values for mode, models in predictions.items()
                   for name, values in models.items()}
        writer.writerow(["model", "family", "market_price_pkr", *columns])
        for i, name in enumerate(catalog):
            writer.writerow([name, component.family(name), y[i], *(round(v[i], 2) for v in columns.values())])
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=COMPONENTS)
    args = parser.parse_args()
    print(json.dumps(train(COMPONENTS[args.component]), indent=2))
