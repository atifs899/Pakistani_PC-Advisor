# RAM price estimates

## Rebuild from the repository root

Use the project virtual environment after installing the dependencies in the README.
Check that all five stores finished collecting before preprocessing. Each store's
latest snapshot is selected independently. A failed collection may leave an older
file in place.

```powershell
.\.venv\Scripts\python.exe -m scrapers.ram all --pages 30
.\.venv\Scripts\python.exe -m preprocessing.ram
.\.venv\Scripts\python.exe -m ml.train ram
.\.venv\Scripts\python.exe -m ml.train ram_brand
.\.venv\Scripts\python.exe -m ml.ram_hybrid
.\.venv\Scripts\python.exe -m ml.predict ram "DDR5 32GB 6000 MT/s DIMM (2x16GB) CL36"
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

The generated data and trained files stay local. See data/processed/ram_audit.csv
for listing flags, ram_coverage.csv for exclusions and ram_training.csv for targets.
The models directory contains the RAM joblib bundle, JSON metrics and per-fold
predictions in ram_validation.csv. Refreshing retail prices changes results.

## 18 December 2026 snapshot

| Store | Listings |
| --- | ---: |
| Czone | 23 |
| JunaidTech | 66 |
| PakByte | 180 |
| ParasTech | 11 |
| TechMatched | 53 |

Of 333 listings, 211 passed the offer filters, including 83 flagged for review.
Titles produced 149 configurations. Of these, 109 had training prices and 73
relied on a single store. The target is the median of each retailer's median
price. Known used items and conflicting URL specifications are excluded from
training. They can appear in offers with condition or verification labels.
Stock may require confirmation. Out-of-stock and build-only items are excluded.

## Validation

Log-target Ridge achieved the lowest mean absolute error across 28 held-out
families. All variants sharing DDR generation, capacity and advertised data
rate were held out together. Features include capacity, log capacity, data
rate, generation, form factor, module count and CAS latency.

| Validation | Mean absolute error | Mean absolute percentage error |
| --- | ---: | ---: |
| One configuration at a time | Rs. 15,496 | 11.15% |
| One family at a time | Rs. 16,722 | 12.29% |
| Family holdout median baseline | Rs. 86,430 | 102.34% |

Family holdout R² was 0.912. These cross-validation results informed model
selection. Future prices and brand premiums may differ substantially.

## Brand estimates and fallback

The audit keeps the original title and adds brand and series. T-Force is grouped
under TeamGroup and XPG retains its retail label. Unknown brands contribute only
to the general model. Series is descriptive because many series have few examples.
The snapshot has no Samsung RAM listings.

The separate ram_brand_coverage.csv contains 217 brand and configuration pairs.
ram_brand_training.csv has 148 eligible price targets across 17 brands. Each
target uses the same store balancing as the general model, within one brand.
The brand model adds a one-hot brand feature to the existing specification features.
Keep ram_brand_model.joblib and ram_model.joblib together for the app.

Both regressors selected log-target Ridge. The following comparison scores the same
148 brand prices across the same 28 held-out families. The earlier 12.29% figure
uses 109 pooled configuration targets and answers a different question.

| Estimator | Mean absolute error | Mean absolute percentage error |
| --- | ---: | ---: |
| General | Rs. 14,445 | 12.12% |
| Brand only | Rs. 13,352 | 11.36% |
| Hybrid | Rs. 13,105 | 11.50% |

The hybrid uses a brand estimate for a trained pair when the brand has at least
three distinct training families. This minimum is a heuristic. During validation,
support counts exclude the held-out family. The hybrid minimizes rupee error here.
Model selection used these folds, so future errors can differ.

Across the full catalog, 141 pairs have brand estimates, 29 use the general model
and 47 have neither estimate. A missing brand artifact also triggers the general
fallback. Rebuild both models from the same snapshot before comparing results.

## Shopping behavior

Select All Brands for pooled estimates or choose a brand to filter store offers
before taking the cheapest three. The dependent memory type, capacity, speed
and form factor filters narrow the configuration list. Similar RAM then shows
other brands, including identical configurations. Best value considers all brands.


Store offers show up to three URLs per selected configuration. Missing
module counts and timings are grouped separately from known values. Check the
original title before ordering. A missing form factor disables alternatives.
With a known form factor, alternatives match generation, capacity, form factor
and module count, including unknown counts grouped together. Similar RAM uses
rates within 10%. Best value ranks MT/s per Rs. 1,000 with a 90% minimum rate
and a price cap from the budget, prediction or cheapest available offer.
Latency may differ. Verify motherboard support, available slots and memory
profiles before purchase.
