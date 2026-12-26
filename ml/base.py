"""Shared contracts and fold-local regression pipelines for component prices."""
from dataclasses import dataclass
from typing import Callable

import numpy as np
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


@dataclass(frozen=True)
class Component:
    """Describe one model's features, target loader, normalization and holdout grouping."""
    name: str
    numeric: tuple[str, ...]  # First feature is the simple regression predictor.
    categorical: tuple[str, ...]
    load_rows: Callable
    normalize: Callable
    family: Callable
    log_candidates: bool = False

    def matrix(self, rows):
        """Build a validated feature matrix with numeric columns before categorical columns."""
        values = []
        for row in rows:
            numbers = [float(row[k]) for k in self.numeric]
            labels = [row[k] for k in self.categorical]
            if not np.isfinite(numbers).all() or any(not label for label in labels):
                raise ValueError("Missing or invalid component features")
            values.append(numbers + labels)
        return np.asarray(values, dtype=object)


def candidates(component):
    """Create unfitted regressors so scaling and encoding are learned within each fold."""
    n = len(component.numeric)
    categories = list(range(n, n + len(component.categorical)))

    def pipeline(regressor, simple=False):
        """Select the first numeric predictor for simple fits or encode the full schema."""
        columns = [("numeric", StandardScaler(), [0] if simple else list(range(n)))]
        if categories and not simple:
            encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
            columns.append(("categories", encoder, categories))
        return make_pipeline(ColumnTransformer(columns), regressor)

    models = {
        "simple": pipeline(LinearRegression(), simple=True),
        "multiple": pipeline(LinearRegression()),
        "ridge": pipeline(Ridge(alpha=1.0)),
    }
    if component.log_candidates:
        for key in ("multiple", "ridge"):
            models["log_" + key] = TransformedTargetRegressor(
                regressor=models[key], func=np.log, inverse_func=np.exp)
    return models
