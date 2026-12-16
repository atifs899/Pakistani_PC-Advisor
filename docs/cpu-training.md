# CPU benchmark integration

Run the following from the repository root after collecting and auditing the store snapshots.

```powershell
.\.venv\Scripts\python.exe -m preprocessing.blender
.\.venv\Scripts\python.exe -m preprocessing.training
.\.venv\Scripts\python.exe -m pytest -q
```

The first command downloads the [Blender Open Data CC0 archive](https://opendata.blender.org/download/) if absent. It streams the compressed JSONL file without extracting it to disk. Keep the local archive for reproducibility. The public latest link changes daily. This run used opendata-2026-12-16-000002+0000.jsonl from a 104 MB ZIP with SHA-256
`f1b7d412c92295c1738c022908b953ca164baf53303d5b2f210517c9696e01d1`.
The generated data/external/blender_scores.csv records each release, model, run count, median, snapshot and archive digest. Rerun this command if the catalog changes.

Each accepted run uses a single socket and one CPU device for all three scenes. Sum the samples per minute from Monster, Junkshop and Classroom and take the median of the run totals per model and release. This measures rendering throughput. Gaming performance can differ. The minimum of three complete submissions is a project choice and does not guarantee independent machines.

The second command verifies or downloads the AMD and Intel CSVs from the [pinned CPU specification repository](https://github.com/felixsteinke/cpu-spec-dataset/tree/c1eb2bf35d30b6bd8ca6940623bf9756a4764776/dataset). The [Ryzen 5 3500X](https://www.techspot.com/specs/cpu/212757-amd-ryzen-5-3500x.html) has a separate reference because the AMD file omitted it. The audit title supplies the model key. No approximate matches or URL substitutions are used.

## Results for the December 16 snapshot

| Check | Models |
| --- | ---: |
| Distinct CPU labels with specifications | 100 |
| Matching Blender 4.5.0 score | 98 |
| At least three complete runs | 97 |
| Usable benchmark and eligible market price | 85 |
| Training prices supported by multiple stores | 56 |
| Training prices with at least one explicit in-stock listing | 62 |

Blender 4.5.0 covered the most labels in this snapshot. Ryzen 3 4100 and Core i9-11900F lacked results for that release. Ryzen 5 1600X had two runs. Twelve other models lacked a qualifying price. See data/processed/cpu_coverage.csv for each decision, specification source and counts.

## Target and limits

The training step reads the full audit, independent of the three shopping recommendations. It filters excluded listings, known used offers and review flags except verify_stock. It takes the median price within each store, then the median across stores, weighting stores equally. Unknown condition and mixed packaging remain. This estimates advertised market prices in PKR. It cannot establish a guaranteed new, in-stock purchase price. Price-based filtering may underrepresent models with large price spreads.

The file data/processed/cpu_training.csv has one row per model. Use model as an identifier, market_price_pkr as the target and socket as a categorical feature. No model has been fitted. For evaluation, compare against a training-fold median baseline and separately measure sensitivity to the 29 single-store and 23 unconfirmed-stock targets. These groups can overlap. Local data files remain outside Git.
