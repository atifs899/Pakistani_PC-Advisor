# PC Search Adviser

The first milestone is a CPU adviser for Pakistani shoppers. It will compare
in-stock offers for an exact model, estimate its market price in PKR from
benchmarks and specifications, and suggest similar CPUs. GPU, RAM and SSD
support will follow once the CPU pipeline works end to end.

## CPU collection

See the [retailer report](docs/cpu-sources.md) for coverage, selectors and limitations.
After setup, try one page per store or follow catalog pagination.

```powershell
.\.venv\Scripts\python.exe -m scrapers.cpu parastech dadducharger
.\.venv\Scripts\python.exe -m scrapers.cpu all --pages 20
.\.venv\Scripts\python.exe -m preprocessing.audit_cpu
.\.venv\Scripts\python.exe -m recommendation.cpu "Ryzen 5 5600"
```

Each run saves dated CSV files in `data/raw`. Check collection warnings before auditing.
The audit reads the latest file per active store. A failed store refresh may leave
an older file in use. Verify the snapshot column. The audit writes `cpu_audit.csv`
and `cpu_models.csv` plus the ranked `cpu_top_three.csv` in `data/processed`.
AMD House is excluded. The model comes from the listing title. The original
product_url remains the purchase link. url_model and url_model_mismatch are
diagnostics only.

Results use snapshot prices. Used, tray and unknown-condition options qualify.
Check stock for cart_enabled or unknown offers. Pass `--skip "PRODUCT_URL"`
to the recommendation command to replace an unavailable listing for that query.
Repeat the option for multiple links. Refresh and rerun the audit to update
saved rankings. Ties prefer confirmed stock, then store name and URL.

## CPU benchmarks and training data

Follow the [benchmark integration guide](docs/cpu-training.md) to generate
model coverage and the regression dataset after the CPU audit.

## Exploratory analysis

Run `python -m ml.report` in the virtual environment after generating the
training files. Open `data/processed/cpu_eda.html` locally to explore price
distributions, correlations, vendor comparisons and held-out errors.
See [Phase 5 findings](docs/cpu-eda.md) for the December snapshot.

## Train and use the price model

After preparing the training files, run `python -m ml.train cpu` and then
`python -m ml.predict cpu "Ryzen 5 5600"` inside the virtual environment.
See the [Phase 6 results and extension guide](docs/cpu-model.md) for the
validation design, local artifacts and instructions for new categories.

## Setup on Windows

Tested with Python 3.14.10. In PowerShell, run these commands from the
repository root on a fresh checkout.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

For an existing environment, rerun the last two commands to verify it.
The tests run offline with sample HTML, an in-memory SQLite database and
small synthetic datasets for regression and model loading.

## Project layout

| Directory | Purpose |
| --- | --- |
| scrapers/stores | Store-specific listing extraction |
| data/raw | Original store listings |
| data/external | Hardware specifications and benchmarks |
| data/processed | Cleaned and matched records |
| preprocessing | Cleaning and product matching |
| database | SQLite schema and queries |
| notebooks | Data exploration |
| ml | Feature preparation, training and evaluation |
| models | Saved model files |
| recommendation | Exact matches and alternative rankings |
| tests | Offline checks and regression tests |

Keep datasets, trained models, local databases and credentials out of Git.
Preserve individual offers and their URLs separately from the representative
price used to train the model.
