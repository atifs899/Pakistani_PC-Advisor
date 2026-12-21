import json
from pathlib import Path
import subprocess

import pytest

from pipeline.stages import MODELS, PAGES, commands, execute, prepare


def test_all_stages_and_component_isolation():
    steps = list(commands(PAGES, "all", False))
    assert steps[:5] == [(f"scrapers.{name}", "all", "--pages", str(limit))
                         for name, limit in PAGES.items()]
    assert steps[5:] == list(commands(PAGES, "prices", True)) + list(commands(PAGES, "train", False))
    assert list(commands(["ram"], "train", False)) == [
        ("ml.train", "ram"), ("ml.train", "ram_brand"), ("ml.ram_hybrid",)]
    assert list(commands(["ssd"], "train", False)) == [("ml.ssd_hybrid",)]
    assert list(commands(["cpu"], "prices", True)) == [
        ("preprocessing.audit_cpu",), ("preprocessing.blender",), ("preprocessing.training",)]
    assert sum(map(len, MODELS.values())) == 8


def test_stage_cannot_reuse_stale_raw_or_publish_training_inputs(tmp_path):
    raw = tmp_path / "data/raw"
    raw.mkdir(parents=True)
    (raw / "shop_ram_old.csv").touch()
    prepare(tmp_path, tmp_path / "live", ["ram"], "prices", False)
    assert not list((tmp_path / "live/data/raw").iterdir())
    prepare(tmp_path, tmp_path / "saved", ["ram"], "prices", True)
    assert (tmp_path / "saved/data/raw/shop_ram_old.csv").exists()
    processed = tmp_path / "data/processed"
    processed.mkdir()
    for name in ("cpu_training", "cpu_coverage", "ram_training", "ram_brand_training", "ssd_training"):
        (processed / f"{name}.csv").touch()
    prepare(tmp_path, tmp_path / "train", ["cpu", "ram"], "train", False)
    assert sorted(p.stem for p in (tmp_path / "train/data/processed").iterdir()) == [
        "cpu_coverage", "cpu_training", "ram_brand_training", "ram_training"]


def test_worker_failure_stops_later_stages(tmp_path, monkeypatch):
    calls = []

    def fail(args, **kwargs):
        calls.append(args)
        assert Path(kwargs["env"]["PC_ADVISER_HOME"]) == tmp_path.resolve()
        return subprocess.CompletedProcess(args, 1)

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(RuntimeError, match="scrapers.gpu"):
        execute(tmp_path, commands(["gpu"], "all", False), tmp_path / "test.log")
    assert len(calls) == 1
