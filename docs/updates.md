# Updating PC Search Adviser

Run commands from the repository root after installing the project dependencies.
The examples use PowerShell. The first command sets a shortcut for the current session.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python -m pipeline.update --status
```

## Choose one operation

| Arguments after `-m pipeline.update` | Result |
| --- | --- |
| `--all` (default) | Collect, preprocess, train and validate all five categories. |
| `--prices` | Refresh store listings, coverage and training tables. Keep current prediction models. |
| `--train` | Train and validate using the active processed data. No retailer requests. |
| `--component gpu` | Run the full update for GPU only. Also works with prices, train and status. |
| `--status` | Show observation dates, eligible listings, validation errors and whether the training prices match the models. |
| `--rollback` | Restore the last published update, including all categories in that run. |

The published snapshot already includes the files needed to run the app and
retrain from processed tables. Successful updates can modify tracked files.
Inspect `git status` before pulling or committing after a refresh.

The component choices are `cpu`, `gpu`, `ram`, `ssd` and `motherboard`.
RAM trains general and brand regressors and compares hybrid routing. SSD
trains general, brand and series regressors and compares hybrid routing.
CPU, GPU and motherboard each train one model.

### Examples

```powershell
# Check training offline on a fresh clone
& $python -m pipeline.update --train --check

# Check the full workflow after caching the benchmark archive and vendor CSVs
& $python -m pipeline.update --all --from-snapshots --check

# Refresh live prices without training
& $python -m pipeline.update --prices

# Retrain all models from those prices
& $python -m pipeline.update --train

# Refresh one category including its models
& $python -m pipeline.update --component ram
```

Add `--check` to any update to run the work and save diagnostics without
publishing files. It still contacts stores unless you use `--from-snapshots`
or `--train`. A subsequent live run collects prices again.

Live collection starts with an empty staging folder. It uses existing retailer
adapters and their request delays. The per-store page caps are 20 for CPU,
35 for GPU and 30 for other categories. If a scraper reports failure the
update stops. Partial-page warnings appear in the log and report and should
be reviewed. The saved snapshot option uses the latest local raw CSV per
store. Those files can have different dates. The benchmark steps reuse the
cached Blender archive. With live collection, missing references download
as needed. Offline CPU and GPU rebuilds require the archive, and CPU also
requires the pinned AMD and Intel tables in `data/external`.
To populate this cache from the repository root without scraping retailers,
run `& $python -m preprocessing.blender` and then
`& $python -m preprocessing.training`. These commands use the bundled CPU
audit and model list and regenerate local benchmark and training tables.
The upstream Blender archive changes over time.

## Reading the result

Each update prints a path under `data/updates/<UTC timestamp>/`. Inspect
`steps.log` for worker output and hybrid metrics. Open `report.json` for
catalog counts, snapshots, changed prices, validation metrics and any failure.
The update exits with code 1 on failure. Status also returns 1 when training
prices differ from the saved validation targets, which can happen after
`--prices`. Status compares targets only. It does not check live inventory.

Default review thresholds are project choices.

- A market target changing by at least 40% is listed with its previous and
  current price. This is a warning.
- Empty or invalid targets, a loss of over 30% of training rows during refresh,
  or less than 70% coverage of previous validation keys during retraining block publication.
- Each fitted model must beat its median baseline on family-holdout MAE.
  For an existing model, the pipeline matches product and family keys and
  scores both generations of held-out predictions against the current prices.
  It blocks a relative increase above 10% in either MAE or MAPE for any model.
  This compares saved cross-validation predictions. It does not measure
  future accuracy or test the fully fitted models on unseen future listings.

A blocked update leaves the active files unchanged. Inspect failed stores,
catalog coverage and matched errors before retrying. Price updates can run
separately if a model needs further work. A new product may lack a price
estimate until retraining or until its specifications are available.

## Publication and recovery

One updater runs at a time. Avoid running manual scrapers or trainers alongside it.
All selected categories pass checks before publication. Each changed file
is replaced individually, so pause Streamlit during publication if other people
are using it. Refresh the app after completion to reload the files.

Changed originals are backed up under the run folder. A write failure triggers
automatic restoration. After an interruption that leaves a pending journal,
run the same recovery command used to undo a completed publication.

```powershell
& $python -m pipeline.update --rollback
```

Rollback verifies file hashes and refuses to overwrite later manual changes.
New files from the reverted run move to its `withdrawn` folder. Earlier raw
snapshots stay available. Checked, failed and unchanged runs are skipped.
Each further rollback steps back one more publication. Keep the history
folder with the catalog. Backups and reports are local and excluded from Git.
The CLI runs on demand and does not install a scheduled task.
