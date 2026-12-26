"""Run existing collection, preprocessing and training commands in a private workspace."""
import os
import shutil
import subprocess
import sys

from pipeline import ROOT

PAGES = {"cpu": 20, "gpu": 35, "ram": 30, "ssd": 30, "motherboard": 30}
MODELS = {name: (name,) for name in PAGES}
MODELS.update(ram=("ram", "ram_brand"), ssd=("ssd", "ssd_brand", "ssd_series"))
PREP = {"cpu": ("audit_cpu", "blender", "training"), "gpu": ("gpu_scores", "gpu")}


def commands(names, mode, saved):
    """Yield module arguments in dependency order, including hybrid comparison steps."""
    if mode != "train":
        if not saved:
            for name in names:
                yield (f"scrapers.{name}", "all", "--pages", str(PAGES[name]))
        for name in names:
            for module in PREP.get(name, (name,)):
                yield (f"preprocessing.{module}",)
    if mode != "prices":
        for name in names:
            if name == "ssd":
                yield ("ml.ssd_hybrid",)
            else:
                for model in MODELS[name]:
                    yield ("ml.train", model)
                if name == "ram":
                    yield ("ml.ram_hybrid",)


def prepare(home, stage, names, mode, saved):
    """Copy only the inputs needed by this mode into a private working directory."""
    # Never seed a live scrape with earlier snapshots. A missing store must fail.
    data = home / "data"
    for folder in ("external", "processed", "raw"):
        (stage / "data" / folder).mkdir(parents=True, exist_ok=True)
    if mode == "train":
        if "cpu" in names:
            shutil.copy2(data / "processed/cpu_coverage.csv", stage / "data/processed")
        for name in names:
            for path in (data / "processed").glob(f"{name}_*training.csv"):
                shutil.copy2(path, stage / "data/processed")
        return
    if saved:
        for name in names:
            for path in (data / "raw").glob(f"*_{name}_*.csv"):
                shutil.copy2(path, stage / "data/raw")
    if "cpu" in names or "gpu" in names:
        files = ["blender.zip"]
        if "cpu" in names:
            files.extend(["amd-cpus.csv", "intel-cpus.csv"])
        for filename in files:
            source = data / "external" / filename
            if source.exists() or saved:
                shutil.copy2(source, stage / "data/external")


def execute(stage, steps, log):
    """Run each worker with an isolated catalog root, stopping at the first nonzero exit."""
    env = dict(os.environ, PC_ADVISER_HOME=str(stage.resolve()), PYTHONIOENCODING="utf-8")
    with log.open("a", encoding="utf-8") as out:
        for step in steps:
            label = " ".join(step)
            print("Running", label, flush=True)
            print("\n>>>", label, file=out, flush=True)
            result = subprocess.run([sys.executable, "-u", "-m", *step], cwd=ROOT,
                                    env=env, stdout=out, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(f"{label} failed. See {log}")
