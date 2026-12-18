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
.\.venv\Scripts\python.exe -m ml.predict ram "DDR5 32GB 6000 MT/s DIMM (2x16GB) CL36"
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

The generated data and trained files stay local. See data/processed/ram_audit.csv
for listing flags, ram_coverage.csv for exclusions and ram_training.csv for targets.
The models directory contains the RAM joblib bundle, JSON metrics and per-fold
predictions in ram_model_validation.csv. Refreshing retail prices changes results.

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

## Shopping behavior

Store offers show up to three URLs per specification across brands. Missing
module counts and timings are grouped separately from known values. Check the
original title before ordering. A missing form factor disables alternatives.
With a known form factor, alternatives match generation, capacity, form factor
and module count, including unknown counts grouped together. Similar RAM uses
rates within 10%. Best value ranks MT/s per Rs. 1,000 with a 90% minimum rate
and a price cap from the budget, prediction or cheapest available offer.
Latency may differ. Verify motherboard support, available slots and memory
profiles before purchase.
