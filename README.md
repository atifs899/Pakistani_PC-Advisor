<img src="ui/tower.svg" align="right" width="156" alt="Illustration of a desktop PC">

# Pakistani PC Advisor

[Open the website](https://pakistanipcadvisor.app) · [Read the project report (PDF)](docs/PC-Search-Adviser-Project-Report.pdf) · [Download the editable report (Word)](PC-Search-Adviser-Project-Report.docx)

**Plan a PC in Pakistani rupees and compare component prices across local stores.** PC Search Adviser is a Streamlit app that combines retailer listings, eight price regressions and a budget-constrained PC builder.

The repository includes **2,660 listings from seven retailers**, eight component price models and an experimental LightGBM model that ranks complete builds. You can run the app immediately after installing dependencies. No API key, database server, scraping or training is required for the first run.

**Build ranking experiment.** Select **Learned ranking (experimental)** under **Ranking model** to try it. The bundled ranker learns from simulated ratings. Price-assisted ranking remains the default. See the [experiment, reviewer instructions and viva guide](docs/ranking/phase-9.md). The regular component update command only retrains the eight price estimators.

[Installation](#installation) · [Try a build](#try-a-build) · [Datasets and models](#datasets-and-models) · [Updates](#updating-prices-and-models) · [Troubleshooting](#troubleshooting)

> **Prices are historical.** The bundled snapshot covers 16–19 December 2026. Confirm stock, condition, compatibility and final prices with each retailer.

## Installation

### Docker Desktop

With Docker Desktop running in Linux container mode, open a terminal in the
folder containing `compose.yaml` and run the following command. If you need
the project files first, use **Code → Download ZIP** and extract the archive.

```sh
docker compose up --build -d
```

Open **[http://127.0.0.1:8502](http://127.0.0.1:8502)** when
`docker compose ps` shows a healthy app. The first build downloads Python and
the dependencies. The image includes the processed data and trained models.
You can skip the local Python installation below.

| Task | Command |
| --- | --- |
| Build only | `docker compose build` |
| Follow the app logs | `docker compose logs -f app` |
| Stop the app | `docker compose stop` |
| Start it again | `docker compose start` |
| Remove the container and keep the image | `docker compose down` |

The port is published only on your computer. If port 8502 is busy, set
`$env:ADVISOR_PORT = "8503"` in PowerShell before starting Compose and open
`http://127.0.0.1:8503`. The app runs as a non-root user with a snapshot of
the catalog. Run dataset updates in the local Python environment, then
rebuild the image with `docker compose up --build -d` once the model and
training prices match.

### Local Python setup

Use [Python 3.14](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads). The tested environment is Windows with 64-bit Python 3.14.10. An internet connection is needed to download the repository and dependencies. After setup, local comparisons and builds work offline.

If you prefer **Code → Download ZIP**, extract the archive and open a terminal in the folder containing `app.py`. Skip the first two commands below.

### Windows PowerShell

```powershell
git clone https://github.com/atifs899/Pakistani_PC-Advisor.git
cd Pakistani_PC-Advisor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pipeline.update --status
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

### macOS and Linux

```bash
git clone https://github.com/atifs899/Pakistani_PC-Advisor.git
cd Pakistani_PC-Advisor
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pipeline.update --status
.venv/bin/python -m streamlit run app.py --server.port 8502
```

Open **[http://127.0.0.1:8502](http://127.0.0.1:8502)**. Keep the terminal open while using the app. Stop it with **Ctrl+C**. To run it again, open the project folder and repeat only the Streamlit command.

The status check should list five component categories and eight models with `prices match`. This means the saved validation targets agree with the training tables. It does not check today's store prices.

## Try a build

1. Open **PC builder**, select **Gaming**, enter **300000** for the budget and leave the reserve blank.
2. Keep the motherboard automatic under **Build preferences**. Leave **ML-assisted ranking** on and choose **Price-assisted**. Allow used parts for this example.
3. Review the selected parts. **View offer** opens a retailer page. **Replace** hides that listing and recalculates the entire build. **Save list** downloads a text file with the prices and links.

With the bundled data and no hidden offers, this example returns the following build.

| Component | Selected item | Listed price (PKR) |
| --- | --- | ---: |
| CPU | Intel Core i5-12600KF | 49,499 |
| GPU | RTX 3080 10 GB | 124,990 |
| Motherboard | DarkFlash Aigo H610 M DDR4 | 18,990 |
| RAM | Crucial 16 GB DDR4 3200 | 25,990 |
| SSD | ADATA Legend 710 1 TB NVMe | 29,990 |
| **Parts subtotal** | | **249,459** |
| Automatic reserve | Power supply, case, cooling and fees | 50,000 |
| **Remaining budget** | | **541** |

The reserve is an allowance. The app does not source those extras. **Auto** sets aside one sixth of the budget up to Rs. 50,000 and can reduce that amount to fit the cheapest qualifying parts. Enter a fixed reserve to protect it, or enter zero if you already own the extras.

### Workload requirements

| Main use | Minimum RAM | Minimum SSD | Graphics |
| --- | ---: | ---: | --- |
| Gaming | 8 GB | 256 GB | Dedicated, at least 4 GB VRAM |
| Programming | 8 GB | 256 GB | Integrated |
| Office & study | 8 GB | 240 GB | Integrated |
| Video editing | 16 GB | 500 GB | Dedicated, at least 6 GB VRAM |
| 3D rendering | 16 GB | 480 GB | Dedicated, at least 8 GB VRAM |

Gaming and Programming prioritize a 512 GB or larger SSD whenever a qualifying build fits after the reserve. The builder checks platform rules, socket and memory generation. Verify exact CPU support, BIOS, ports, RAM slots, power connectors and physical clearance before buying. Blender scores are proxies for performance, not game FPS.

### Compare individual parts

Choose **CPU**, **GPU**, **RAM**, **Motherboard** or **SSD**, select a model and optionally enter a price limit. **Compare prices** shows up to three matching offers, similar products and value alternatives. Board comparisons use chipset and platform prices. RAM supports brand and memory filters. SSD search includes brand, series, interface and capacity.

Hiding an unavailable listing promotes the next eligible offer and excludes that URL from the builder for the session. Use **Restore hidden offers** in the same category to bring it back.

## How it works

```mermaid
flowchart LR
    A[Retailer pages] --> B[Raw snapshots]
    B --> C[Audit and normalize]
    C --> D[Eligible offers]
    C --> E[Training targets]
    E --> F[Eight price models]
    D --> G[Component search]
    F --> G
    D --> H[PC builder]
    F -->|Optional price bonus| H
    H --> J[Up to 200 eligible combinations]
    F --> J
    J --> K[Optional LambdaRank model]
    K --> I
    G --> I[Streamlit]
    H --> I
```

- **Collection.** Requests and Beautiful Soup read store-specific HTML. The audit preserves the original URL, identifies the product from its title, flags conflicts and records availability.
- **Price estimation.** The pipeline aggregates eligible listings within each store, then takes the median across stores. It evaluates regression candidates with product and family holdouts and selects by family mean absolute error. RAM and SSD use more specific estimates when enough brand or series evidence exists.
- **Build selection.** The optimizer ranks compatible combinations using workload weights, benchmarks and capacities. ML-assisted ranking can award up to one bonus point per component priced below its estimate. It cannot spend more on parts than the performance-only result. The budget always uses listed PKR prices.

See the [builder formulas and compatibility rules](docs/pc-builder.md) and [code guide](docs/code-guide.md).

## Datasets and models

The snapshot draws from BuyersPK, Czone, Daddu Charger, JunaidTech, PakByte, ParasTech and TechMatched. Coverage varies by category. The project also uses [Blender Open Data](https://opendata.blender.org/) and [CPU specifications](docs/cpu-training.md).

| Component | Raw listings | Training targets | Selected estimator | Family MAPE |
| --- | ---: | ---: | --- | ---: |
| [CPU](docs/cpu-model.md) | 328 | 85 | Ridge | 20.02% |
| [GPU](docs/gpu-model.md) | 669 | 45 | Linear on log price | 16.80% |
| [RAM](docs/ram-model.md) | 333 | 109 general, 148 branded | Two log-price Ridge models | 11.50% hybrid |
| [SSD](docs/ssd-model.md) | 391 | 123 shared across tiers | Three log-price Ridge models | 12.02% hybrid |
| [Motherboard](docs/motherboard.md) | 939 | 441 | Ridge on log price | 20.61% |

MAPE is the mean absolute percentage error on held-out product groups. Lower is better. The RAM and SSD entries measure the combined routing rules, so they differ from the individual model errors in `--status`. These results measure historical prediction error. They cannot guarantee a future price or the performance of a complete PC.

| Included files | Contents |
| --- | --- |
| [data/raw](data/raw) | 30 timestamped store CSVs used in the bundled audits |
| [data/processed](data/processed) | Listing audits, feature coverage, eligible training targets and CPU summaries |
| [data/external](data/external) | Derived CPU and GPU benchmark scores |
| [models](models) | Eight Joblib predictors, JSON metadata and held-out predictions in CSV format |

Use only trusted Joblib files. Loading a malicious serialized model can execute code. The loader checks the exact scikit-learn version, so install the pinned dependencies in [requirements.txt](requirements.txt).

## Updating prices and models

To check the current files and rehearse training without publishing changes, run these commands from the repository root in PowerShell. On macOS or Linux skip the variable assignment and replace `& $python` with `.venv/bin/python`.

```powershell
$python = ".\.venv\Scripts\python.exe"

# Inspect the bundled files
& $python -m pipeline.update --status

# Test retraining from local tables without publishing changes
& $python -m pipeline.update --train --check

```

When ready to update, choose **one** command in the same terminal.

| PowerShell command | What changes |
| --- | --- |
| `& $python -m pipeline.update --prices` | Scrape and preprocess all categories while keeping the saved models |
| `& $python -m pipeline.update --train` | Refit the eight models from local processed tables without scraping |
| `& $python -m pipeline.update --component gpu` | Refresh and train only the GPU category |
| `& $python -m pipeline.update --all` | Collect, prepare, train, validate and publish all categories in one run |
| `& $python -m pipeline.update --rollback` | Restore the previous publication from local backups |

Add `--check` to an update for a rehearsal without publication. A live collection still contacts stores. Rebuilding CPU and GPU benchmarks uses a large Blender ZIP and CPU preparation uses pinned vendor tables. These source files are separate from the included scores. The live workflow downloads missing references. For an offline raw rebuild with `--from-snapshots`, first cache those references as described in the [update guide](docs/updates.md).

Updates can modify tracked datasets and models. Run `git status` before pulling new changes. Keep local updates and backups separate from the published snapshot. Review `data/updates/<timestamp>/report.json` and `steps.log` for warnings or failed checks, then refresh Streamlit.

## Development and testing

| Path | Responsibility |
| --- | --- |
| [app.py](app.py) and [ui/](ui) | Streamlit entry point, selection controls, offer cards and downloads |
| [scrapers/](scrapers) and [preprocessing/](preprocessing) | Retail adapters, product matching and training tables |
| [ml/](ml) | Feature definitions, regression, validation and hybrid prediction |
| [recommendation/](recommendation) | Offer ranking, platform checks and build optimization |
| [pipeline/](pipeline) | Staged updates, quality checks, backups and recovery |
| [tests/](tests) | Offline tests using sample HTML, temporary files and simulated UI interactions |

Run the tests and a sample prediction in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ml.predict cpu "Ryzen 5 5600"
.\.venv\Scripts\python.exe -m recommendation.cpu "Ryzen 5 5600" --budget 34000
```

For the individual collection commands, analysis report and Python API, see the [CPU workflow](docs/cpu-workflow.md). The [retailer guide](docs/cpu-sources.md) explains the store selectors and collection limits.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| PowerShell cannot find Python | Install Python 3.14 or use `py -3.14 -m venv .venv` if the launcher is installed. |
| Streamlit fails to import a package | Use the virtual environment's Python for both installation and launch. Run `python -m pip check` with that interpreter. |
| Incompatible model or missing estimate | Reinstall the pinned requirements. If only one product is affected, it may have a listing without enough training evidence. |
| Missing CSV files | Check that the clone includes `data/processed`. Run the commands from the directory containing `app.py`. |
| Port 8502 is busy | Use `--server.port 8503` and open `http://127.0.0.1:8503`. |
| No build fits | Check the reserve, hidden listings, selected motherboard and profile minimums. The displayed shortfall uses the current catalog. |
