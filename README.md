# PC Search Adviser

The first milestone is a CPU adviser for Pakistani shoppers. It will compare
in-stock offers for an exact model, estimate its market price in PKR from
benchmarks and specifications, and suggest similar CPUs. GPU, RAM and SSD
support will follow once the CPU pipeline works end to end.

## Phase 0

The development environment and offline smoke tests are ready. The next step
is to check store access, identify a benchmark dataset and verify that we can
match CPU models across sources before writing scrapers.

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
The tests use sample HTML and an in-memory SQLite database. They make no
network requests. We will add analysis, ML and Streamlit dependencies as
those features are implemented.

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
