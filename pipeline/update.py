"""Refresh saved prices, train component models, or inspect the current catalog."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from pipeline import HOME
from pipeline.checks import inspect_models, inspect_prices, status
from pipeline.stages import PAGES, commands, execute, prepare
from pipeline.storage import exclusive, publish, restore, write_json


def arguments(argv):
    """Parse one operation and reject combinations that cannot run safely."""
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    for mode, help_text in [
        ("all", "Collect, process and train (default)"),
        ("prices", "Collect and process without changing models"),
        ("train", "Train from the active processed tables without scraping"),
        ("status", "Show catalog dates and model validation errors"),
        ("rollback", "Undo the last published update or recover an interrupted publication"),
    ]:
        actions.add_argument("--" + mode, dest="mode", action="store_const", const=mode, help=help_text)
    parser.set_defaults(mode="all")
    parser.add_argument("--component", choices=PAGES, help="Limit to one component")
    parser.add_argument("--from-snapshots", action="store_true", help="Use local raw snapshots and cached references")
    parser.add_argument("--check", action="store_true", help="Run the requested update without publishing it")
    args = parser.parse_args(argv)
    if args.from_snapshots and args.mode not in ("all", "prices"):
        parser.error("--from-snapshots requires --all or --prices")
    if args.mode in ("status", "rollback") and args.check:
        parser.error("--check requires an update")
    if args.mode == "rollback" and args.component:
        parser.error("Rollback applies to an entire update")
    return args


def update(home, run, names, args):
    """Stage one request, validate before publication and retain diagnostics on failure."""
    mode, saved = args.mode, args.from_snapshots
    log = run / "steps.log"
    report = dict(mode=mode, components=names, from_snapshots=saved, check=args.check,
                  catalogs={}, models={}, price_changes={}, blocked=[], state="failed")
    print("Update report:", run / "report.json", flush=True)
    try:
        with TemporaryDirectory(dir=run) as folder:
            stage = Path(folder)
            prepare(home, stage, names, mode, saved)
            if mode != "train":
                execute(stage, commands(names, "prices", saved), log)
                inspect_prices(home, stage, names, report)
                for key, changes in report["price_changes"].items():
                    print(f"Review {len(changes)} price changes of at least 40% for {key} in the report.")
            if mode != "prices" and not report["blocked"]:
                execute(stage, commands(names, "train", False), log)
                inspect_models(home, stage, names, report)
                for key, result in report["models"].items():
                    metrics = result["family"]
                    print(f"{key}: {result['winner']}, family MAE Rs. {metrics['mae']:,.0f}, "
                          f"MAPE {metrics['mape_pct']:.2f}%")
            if report["blocked"]:
                report["state"] = "blocked"
                raise ValueError("Publication blocked. " + ". ".join(report["blocked"]))
            if args.check:
                report["state"] = "checked"
            else:
                count = publish(home, run, stage, mode, saved)
                report.update(state="published" if count else "unchanged", changed_files=count)
            print("Update", report["state"])
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        if log.exists():
            report["collection_warnings"] = collection_warnings(log)
            if report["collection_warnings"]:
                print(f"Review collection warnings in {log}")
        write_json(run / "report.json", report)


def collection_warnings(log):
    """Extract scraper messages while omitting ordinary listing-count lines."""
    warnings = []
    collecting = False
    for line in log.read_text(encoding="utf-8").splitlines():
        if line.startswith(">>> "):
            collecting = line.startswith(">>> scrapers.")
        elif collecting and line and " listings -> " not in line:
            warnings.append(line)
    return warnings


def main(argv=None, home=HOME):
    """Return zero on success and require recovery before a new update can start."""
    args = arguments(argv)
    names = [args.component] if args.component else list(PAGES)
    history = home / "data/updates"
    try:
        if args.mode == "status":
            if next(history.glob("*/pending.json"), None):
                raise RuntimeError("Interrupted publication. Run --rollback first.")
            return int(not status(home, names))
        with exclusive(history):
            pending = max(history.glob("*/pending.json"), default=None)
            if args.mode == "rollback":
                journal = pending or max(history.glob("*/published.json"), default=None)
                if not journal:
                    raise ValueError("No published update to restore")
                restore(home, journal)
                print("Restored the files from before", journal.parent.name)
            else:
                if pending:
                    raise RuntimeError("Interrupted publication. Run --rollback first.")
                run = history / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                run.mkdir()
                update(home, run, names, args)
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"Update failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
