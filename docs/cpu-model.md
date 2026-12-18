# CPU price model · Phase 6

Ridge regression won on the December 16, 2026 training snapshot. The saved model estimates an advertised CPU price in Pakistani rupees. Use retailer listings for the actual cheapest offers. The example Ryzen 5 5600 produced a fitted estimate of PKR 36,238 against its training target of PKR 33,500.

## Validation

Each column pools one held-out prediction per CPU across the same 85 rows. Model folds leave out one exact model. Family folds hold out every suffix variant sharing a vendor, product line, tier and base model number. For example, Ryzen 5 5600 and 5600X share a fold. The 49 family folds do not hold out a whole architecture or generation.

| Estimator | Model MAE (PKR) | Family MAE (PKR) | Family RMSE (PKR) | Family R² |
| --- | ---: | ---: | ---: | ---: |
| Training median | 32,965 | 33,597 | 45,011 | −0.049 |
| Blender score only | 15,443 | 15,439 | 23,376 | 0.717 |
| Multiple linear | 15,228 | 15,214 | 23,310 | 0.719 |
| Ridge, alpha 1 | 14,433 | 14,602 | 23,134 | 0.723 |

The selection criterion was lowest family MAE among the three regressors. The winner must beat the fold-specific median. Numeric scaling and category encoding are fitted separately in every fold. Multiple linear and Ridge use Blender 4.5.0 rendering score, cores, threads, boost GHz, release year, brand and socket. Store counts, names of individual models and prices are excluded from the predictors.

Ridge reduced family MAE by about PKR 837 versus score alone. The largest family error was PKR 146,948 for Ryzen 9 9950X3D2, supported by a single retailer and three benchmark runs. This row was retained. The same folds informed selection, so the scores are exploratory. A fresh snapshot is needed to assess price drift. The final pipeline was refit on all 85 rows. Predictions on the saved catalog are fitted values.

## Local usage

After [preparing the inputs](cpu-training.md), run these commands from the project root.

```powershell
.\.venv\Scripts\python.exe -m ml.train cpu
.\.venv\Scripts\python.exe -m ml.predict cpu "Intel Core i5-12400F"
```

The training command replaces the component's local artifacts in `models/`. The joblib file contains the fitted pipeline, metadata and feature lookup. Load only trusted local artifacts. The JSON sidecar records the input digest, versions and scores. The validation CSV has one row per CPU and separate held-out predictions for each estimator and split strategy. This run used Python 3.14, scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1 and joblib 1.6.0. Retrain after changing the dependency versions or data.

## Adding another component

Define a Component in `ml/components/` and register it in COMPONENTS. Its loader must return one record per canonical model with a positive market_price_pkr target. Specify numeric features with the simple predictor first, categorical labels, name normalization and a family key. Supply only features available before seeing prices. Use the shared train command with the new registry key. Each component has separate files.

Python callers can use `ml.predict.predict_price("cpu", "Ryzen 5 5600")`. For a model absent from the saved lookup, supply a complete compatible feature dictionary using the features keyword. Name lookup alone refuses missing variants. The CLI supports only registered components and names in their saved catalog.
