# PC Search Adviser code guide

Start at [app.py](../app.py) to trace a user action or
[pipeline/update.py](../pipeline/update.py) to trace a catalog update.
The app reads saved catalogs. Opening the builder does not trigger a scrape.

## Follow a listing through the system

1. [The crawler](../scrapers/cpu.py) follows the configured store pages.
   [Store adapters](../scrapers/stores/cpu.py) extract titles, links,
   prices and availability. The other component scrapers reuse this code.
   A cart button alone produces a different status from confirmed stock.
2. [The shared audit](../preprocessing/listings.py) reads the newest file per
   store for GPU, RAM, SSD and motherboard. [CPU auditing](../preprocessing/audit_cpu.py)
   also checks duplicates and price gaps. A normalized model groups listings.
   Keep the original URL so a shopper can still reach the exact product.
3. In `data/processed`, audit tables describe individual offers, coverage
   tables record product features and exclusion reasons, and training tables
   contain eligible market prices. A cheaper used product can appear in a
   search while being excluded from the representative training price.
4. [Component definitions](../ml/components/__init__.py) map each model key
   to its feature schema, training loader and holdout groups.
   [Evaluation](../ml/evaluate.py) compares candidates on the same splits.
   [Training](../ml/train.py) refits the winner and checks the saved predictor.
   Load Joblib files only from trusted sources.
5. [The advisor](../recommendation/engine.py) ranks store offers and looks
   up an estimate when one is available. For example, a RAM search can
   keep the user's brand filter while falling back to a general estimate.
   [The builder](../recommendation/build.py) sums advertised prices and
   the reserve. Estimates affect ranking, never the price charged to the budget.

## Find the right place to make a change

| Symptom | Inspect first | Relevant tests |
| --- | --- | --- |
| A store stops returning products | Store selectors and pagination in `scrapers/stores/cpu.py` and `scrapers/cpu.py` | `tests/test_cpu.py` |
| A product disappears during matching | Its audit flags and coverage exclusion, then the component parser in `preprocessing/` | `tests/test_audit_cpu.py`, `tests/test_gpu_data.py`, `tests/test_ram.py`, `tests/test_ssd.py`, `tests/test_motherboard.py` |
| An estimate is missing or unsuitable | `ml/predict.py`, the component schema and the brand or series routing rules | `tests/test_ml_train.py`, `tests/test_ram_brand_advisor.py`, `tests/test_ssd_advisor.py` |
| A build exceeds expectations or has no options | `USAGES`, `utility`, `recommend_build` and the board compatibility checks | `tests/test_build.py`, `tests/test_build_prices.py` |
| A filter, hidden link or price view looks stale | Session keys in `ui/views.py` and `ui/builder.py`, then the files in each category's `sources` in `ui/catalog.py` | `tests/test_streamlit.py`, `tests/test_ui_catalog.py` |
| An update fails or needs recovery | The run's `steps.log`, `report.json` and the [update guide](updates.md) | `tests/test_pipeline.py`, `tests/test_pipeline_updates.py` |

## Safe maintenance

- The remaining `.gitkeep` files preserve directories for raw data, external
  references, processed data and models in a fresh checkout. Active Python
  packages use `__init__.py` for package identity, documentation or registration.
- Git tracks the published snapshot and model bundles. Refreshing them can
  change tracked files. New snapshots and local journals are ignored by default.
  Retain the journals and backups in `data/updates` for pipeline rollback.
- Use the project virtual environment. Run `python -m pytest -q` for offline
  checks and `python -m pipeline.update --status` to inspect existing artifacts.
  A fresh checkout includes the processed tables and models for this check.
- For a rehearsal with existing snapshots and cached references, run
  `python -m pipeline.update --all --from-snapshots --check`. This writes
  diagnostics without publishing replacement prices or models. For CPU and
  GPU preparation, cache the source files described in the [update guide](updates.md) first.
