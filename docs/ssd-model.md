# Internal SSD search and price estimates

## Rebuild

Run from the repository root with the dependencies in the README. Verify that
all six retailers produced new snapshots before preprocessing. The audit reads
the latest saved file for each retailer, which can include an older snapshot
after a failed collection.

```powershell
.\.venv\Scripts\python.exe -m scrapers.ssd all --pages 30
.\.venv\Scripts\python.exe -m preprocessing.ssd
.\.venv\Scripts\python.exe -m ml.ssd_hybrid
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

The repository includes a working snapshot and fitted models. The processed directory
contains ssd_audit.csv, ssd_coverage.csv and ssd_training.csv. Training saves
three joblib bundles, JSON metadata and validation CSVs in models. Rebuild
all three together so the fallback tiers use the same snapshot.

## Retail evidence

| Retailer | Collected | Eligible for display |
| --- | ---: | ---: |
| JunaidTech | 126 | 85 |
| PakByte | 146 | 68 |
| TechMatched | 70 | 13 |
| Czone | 35 | 22 |
| BuyersPK | 13 | 9 |
| ParasTech | 1 | 1 |
| Total | 391 | 198 |

The broader storage catalogs include unrelated products. The parser excludes
external storage, enclosures, ambiguous capacities and unresolved products.
Recognized series use the title for identity and keep the original URL.
Missing interface, generation or format may be inferred from consistent
observations in that brand and series. Check inferred attributes and the
original title. Heatsinks and other SKU variations may share an entry.

The catalog contains 148 distinct configurations. Of those, 123 have training
targets across 20 brands and 62 brand and series combinations. Each target is
the median of the retailers' median prices. Known used drives and title/URL
conflicts may appear with warnings but do not train the model. Verify stock,
especially where the store showed only an enabled cart button.

## Hybrid validation

All three models selected log-target Ridge. General features include capacity
in decimal GB, log capacity, interface, format and listed PCIe generation.
The brand model adds brand and the series model adds brand and product line.
Each validation fold holds out all drives with one capacity and interface,
including all brands and formats. The 21 folds reuse the same 123 targets.

| Method | Mean absolute error | Mean absolute percentage error |
| --- | ---: | ---: |
| General | Rs. 12,197 | 16.79% |
| Brand | Rs. 9,762 | 12.31% |
| Brand and series | Rs. 9,221 | 12.27% |
| Hybrid | Rs. 9,324 | 12.02% |

The hybrid uses the series model with at least two distinct training groups
in the product line. Otherwise it uses brand with at least three groups or
falls back to general. These thresholds are heuristics. Support is recalculated
without the held-out group. The validation folds informed model selection,
so these results may differ from future retail prices. The largest hybrid miss
was about Rs. 189,455 on the WD SN850P 8TB.

The fitted catalog provides 94 series estimates, 21 brand estimates and eight
general estimates. The other 25 lack a trained price and show unavailable.

## Using the app

Filter by brand, series, capacity, interface and format to select a drive.
Compare prices shows up to three eligible URLs for that model. Hide an offer
to reveal the next available one. Similar SSDs include other brands within
10% of the selected capacity. Best value ranks GB per Rs. 1,000 with at least
90% of the selected capacity. The limit is the budget, estimate or cheapest
exact offer, in that order. Both comparisons require the same interface and
physical format, including known M.2 length. Confirm system compatibility,
speed, endurance, condition and warranty separately.
