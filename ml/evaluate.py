"""Compare regressors using identical model and family holdouts."""
import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import LeaveOneGroupOut, LeaveOneOut, cross_val_predict

from ml.base import candidates


def evaluate(component, rows):
    """Return the best regressor by family MAE, fold metrics and held-out predictions."""
    labels = [r["model"] for r in rows]
    families = [component.family(k) for k in labels]
    if len(set(labels)) != len(rows) or len(set(families)) < 3:
        raise ValueError("Need unique models and at least three families")
    data = component.matrix(rows)
    prices = np.asarray([r["market_price_pkr"] for r in rows], dtype=float)
    if not np.isfinite(prices).all() or min(prices) <= 0:
        raise ValueError("Invalid market prices")
    estimators = {"median": DummyRegressor(strategy="median"), **candidates(component)}
    metrics = {}
    predictions = {}
    for name, cv in (("model", LeaveOneOut().split(data)),
                     ("family", LeaveOneGroupOut().split(data, groups=families))):
        splits = list(cv)
        metrics[name], predictions[name] = {}, {}
        for key, estimator in estimators.items():
            pred = cross_val_predict(estimator, data, prices, cv=splits)
            metrics[name][key] = {
                "mae": mean_absolute_error(prices, pred),
                "mape_pct": float(np.mean(np.abs((prices - pred) / prices)) * 100),
                "rmse": root_mean_squared_error(prices, pred),
                "r2": r2_score(prices, pred),
            }
            predictions[name][key] = pred
    # Prefer transfer to unseen product families. The median is a control.
    winner = min(candidates(component), key=lambda k: metrics["family"][k]["mae"])
    return winner, metrics, predictions
