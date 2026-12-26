# PC Search Adviser

The Streamlit app compares Pakistani CPU, GPU, RAM, motherboard and SSD listings, estimates market
prices and recommends alternatives. CPU alternatives share a socket. GPU
alternatives have at least the selected VRAM. RAM comparisons use advertised transfer rates
within a matching generation, capacity, form factor and module count. SSD alternatives
match the interface and physical format and compare capacity per rupee.
See the [SSD setup and validation report](docs/ssd-model.md).
See the [GPU report](docs/gpu-model.md) and [RAM setup and validation](docs/ram-model.md).

See [motherboard setup and validation](docs/motherboard.md) for board search and builder data.

## Refresh the catalog and models

After setup, run this from the project root in PowerShell to collect new
prices, prepare the five datasets and retrain all eight price models.

```powershell
.\.venv\Scripts\python.exe -m pipeline.update --all
```

Use `--prices` for a price refresh, `--train` for training only or `--status`
to inspect the current files. Add `--component gpu` to limit an update or
`--check` to test it without publication. Read the [update guide](docs/updates.md)
for quality checks, reports, offline rebuilds and rollback.

## Plan a PC

PC Builder opens with **ML-assisted ranking** enabled. It compares store
prices with the existing component models and shows how the selected parts
differ from the performance-only build. Turn the switch off for the original
ranking. Both modes use listed PKR prices for the budget.

Open **PC builder**, choose a use and enter the total budget in PKR. Set aside
an allowance for the PSU, case, cooling and fees. The builder
prices the motherboard, CPU, desktop RAM and internal SSD, plus a dedicated GPU for gaming,
video editing and 3D rendering. Programming and office builds use integrated
graphics. See the [selection rules and compatibility limits](docs/pc-builder.md).

## Run the frontend

After setup and the CPU audit, run this command from the repository root.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

Open [PC Search Adviser](http://127.0.0.1:8502) on the same PC. Select a motherboard, CPU, GPU, RAM configuration or internal SSD,
optionally enter a maximum price in PKR, and click **Compare prices**.
The × button hides an offer across the session. Use **Restore hidden offers**
to clear those choices. Store links open retailer pages. No purchases are made
by this app. Stop the server with Ctrl+C in the terminal that launched it.

The app reads saved snapshots. It requires `data/processed/cpu_audit.csv`.
Generate coverage and train the model for alternatives and estimates. Data
and model files are ignored by Git. On a fresh clone follow the steps below
before launching. Rerun the app after refreshing files to load their new versions.

For RAM, choose **All Brands** or filter by brand, memory type, capacity, speed
and form factor. A **General estimate** uses prices across brands when the
selected brand has limited data. Follow the [RAM rebuild steps](docs/ram-model.md)
to generate both local models and the brand columns.

### Add another category

In `ui/catalog.py`, supply the category's loader, default model, specification
formatter, benchmark field, comparison guidance and input file paths. The loader
returns an adviser with names, listings and a recommend method accepting budget
and unavailable URLs. Adapt results to the exact, similar and value sections in
`ui/views.py`. Ranking and compatibility checks belong in the category engine.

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

## CPU recommendations

After training, compare offers with the local model estimate. Use a budget
to cap all results or pass repeated `--skip` URLs for unavailable listings.

```powershell
.\.venv\Scripts\python.exe -m recommendation.cpu "Ryzen 5 5600" --budget 34000
.\.venv\Scripts\python.exe -m recommendation.cpu "Intel Core i5-12400F" --json
```

For an application, load the saved model and snapshot once per refresh.

```python
from recommendation.engine import CpuAdvisor

advisor = CpuAdvisor.load()
result = advisor.recommend("Ryzen 5 5600", budget=34000, unavailable=[])
```

- `exact` returns up to three cheapest distinct URLs. A positive
  `below_estimate_pkr` means the listing costs less than the fitted estimate.
  This difference is uncertain. Family validation MAE was about PKR 14,602.
- `similar` ranks up to three other models within 10% of the selected
  Blender score by absolute score difference, then price.
- `value` ranks up to three other models with at least 90% of the selected
  score by rendering points per PKR 1,000. Without a budget, this section
  uses the predicted price as its cap, falling back to the cheapest exact
  price. Similar and exact matches have no default cap.

Each alternative uses its cheapest eligible offer. Both rankings require
the same socket, same Blender release and at least three runs per CPU.
Models may appear in both sections. Check BIOS support, motherboard limits
and integrated graphics needs separately. Rendering results may differ
from gaming performance. Offers include unknown stock, mixed packaging
and used parts. Prices omit shipping and checkout charges.

Missing model artifacts or unknown trained variants leave the estimate
empty. Missing benchmark coverage leaves the alternative lists empty.
Exact offers remain available from the audit. Refresh the snapshot and
reload the advisor to pick up changed prices and availability.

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
The tests run offline using sample retailer HTML, temporary catalog files,
synthetic training data and Streamlit's test runner. The app reads CSV
tables and local model bundles. It does not require a database server.

## Project layout

See the [code guide](docs/code-guide.md) to trace a listing from a store
page to the builder, locate the relevant tests and understand which files
must survive a cleanup.

| Directory | Purpose |
| --- | --- |
| scrapers/stores | Store-specific listing extraction |
| data/raw | Original store listings |
| data/external | Hardware specifications and benchmarks |
| data/processed | Cleaned and matched records |
| preprocessing | Cleaning and product matching |
| pipeline | Collection, validation, publication and rollback commands |
| data/updates | Local update logs, reports and recovery files |
| ml | Feature preparation, training and evaluation |
| models | Saved model files |
| recommendation | Store comparisons, compatibility checks and PC build selection |
| ui | Streamlit controls, result views, illustrations and styling |
| docs | Component methods, validation results and operating instructions |
| tests | Offline checks and regression tests |

Keep datasets, trained models, local databases and credentials out of Git.
Preserve individual offers and their URLs separately from the representative
price used to train the model.
