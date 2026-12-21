"""Exercise updates without network access or changes to the working catalog."""
import json
from pathlib import Path

import pytest

from pipeline import update
from pipeline.storage import exclusive, publish


def write(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def catalog(root, price=100):
    write(root, "data/processed/gpu_audit.csv",
          "status,observed_utc,snapshot\ncandidate,2026-01-01,shop.csv\n")
    write(root, "data/processed/gpu_coverage.csv", "model\ncard\n")
    return write(root, "data/processed/gpu_training.csv", f"model,market_price_pkr\ncard,{price}\n")


def model(root, price=100, prediction=90):
    write(root, "models/gpu_model.json", json.dumps(dict(component="gpu", winner="ridge", models=1)))
    write(root, "models/gpu_validation.csv",
          f"model,family,market_price_pkr,family_ridge\ncard,G,{price},{prediction}\n")
    return write(root, "models/gpu_model.joblib", str(prediction))


def report(root):
    return json.loads(max(root.glob("data/updates/*/report.json")).read_text())


def test_prices_only_status_check_and_restore(tmp_path, monkeypatch):
    target = catalog(tmp_path)
    bundle = model(tmp_path)
    assert update.main(["--status", "--component", "gpu"], tmp_path) == 0

    def collect(stage, steps, log):
        assert next(steps)[0] == "scrapers.gpu"
        catalog(stage, 155)
        write(stage, "data/raw/shop_gpu_new.csv", "new")

    monkeypatch.setattr(update, "execute", collect)
    args = ["--prices", "--component", "gpu"]
    assert update.main(args + ["--check"], tmp_path) == 0
    assert report(tmp_path)["state"] == "checked"
    assert "100" in target.read_text()
    assert update.main(args, tmp_path) == 0
    assert report(tmp_path)["price_changes"]["gpu"]["card"] == [100, 155]
    assert "155" in target.read_text() and bundle.read_text() == "90"
    assert update.main(["--status", "--component", "gpu"], tmp_path) == 1
    assert update.main(["--rollback"], tmp_path) == 0
    assert "100" in target.read_text()
    assert not (tmp_path / "data/raw/shop_gpu_new.csv").exists()
    assert update.main(["--rollback"], tmp_path) == 1


def test_train_compares_same_current_prices_and_blocks_regression(tmp_path, monkeypatch):
    catalog(tmp_path, 110)
    bundle = model(tmp_path, 100, 90)

    def train(stage, steps, log):
        assert list(steps) == [("ml.train", "gpu")]
        model(stage, 110, 80)

    monkeypatch.setattr(update, "execute", train)
    args = ["--train", "--component", "gpu"]
    assert update.main(args, tmp_path) == 1
    result = report(tmp_path)
    assert result["models"]["gpu"]["previous_matched"]["mae"] == 20
    assert result["models"]["gpu"]["new_matched"]["mae"] == 30
    assert result["state"] == "blocked" and bundle.read_text() == "90"
    monkeypatch.setattr(update, "execute", lambda stage, *_: model(stage, 110, 109))
    assert update.main(args, tmp_path) == 0
    assert bundle.read_text() == "109"
    bundle.write_text("manual edit")
    assert update.main(["--rollback"], tmp_path) == 1
    assert bundle.read_text() == "manual edit"


def test_failed_collection_cannot_publish(tmp_path, monkeypatch):
    target = catalog(tmp_path)

    def fail(stage, steps, log):
        catalog(stage, 300)
        raise RuntimeError("store unavailable")

    monkeypatch.setattr(update, "execute", fail)
    assert update.main(["--component", "gpu"], tmp_path) == 1
    assert report(tmp_path)["state"] == "failed"
    assert "100" in target.read_text()


def test_collection_loss_blocks_before_training_and_records_warnings(tmp_path, monkeypatch):
    target = catalog(tmp_path)
    with target.open("a") as file:
        file.write("second,150\n")

    def collect(stage, steps, log):
        assert next(steps)[0] == "scrapers.gpu"
        catalog(stage)
        log.write_text(">>> scrapers.gpu all --pages 35\nshop: partial catalog, 1 of 2\n"
                       "shop: 1 listings -> shop.csv\n>>> preprocessing.gpu\naudit 1\n")

    monkeypatch.setattr(update, "execute", collect)
    assert update.main(["--component", "gpu"], tmp_path) == 1
    result = report(tmp_path)
    assert result["state"] == "blocked" and "30%" in result["blocked"][0]
    assert result["collection_warnings"] == ["shop: partial catalog, 1 of 2"]
    assert "second" in target.read_text()


def test_unmatched_family_cannot_replace_existing_model(tmp_path, monkeypatch):
    catalog(tmp_path)
    bundle = model(tmp_path)

    def train(stage, steps, log):
        model(stage, prediction=100)
        validation = stage / "models/gpu_validation.csv"
        validation.write_text(validation.read_text().replace("card,G,", "card,H,"))

    monkeypatch.setattr(update, "execute", train)
    assert update.main(["--train", "--component", "gpu"], tmp_path) == 1
    assert "overlap" in report(tmp_path)["blocked"][0]
    assert bundle.read_text() == "90"


@pytest.mark.parametrize("value", ["0", "-20", "NaN", "inf"])
def test_invalid_market_prices_do_not_publish(tmp_path, monkeypatch, value):
    target = catalog(tmp_path)
    monkeypatch.setattr(update, "execute", lambda stage, *_: catalog(stage, value))
    assert update.main(["--prices", "--component", "gpu"], tmp_path) == 1
    assert "Invalid" in report(tmp_path)["error"]
    assert "100" in target.read_text()


def test_publication_failure_rolls_back_replaced_files(tmp_path, monkeypatch):
    stage, run = tmp_path / "stage", tmp_path / "run"
    for name in ("a", "b"):
        write(tmp_path, "models/" + name, "old")
        write(stage, "models/" + name, "new")
    original = Path.replace
    attempts = []

    def interrupt(path, dest):
        if path.parent == stage / "models":
            attempts.append(path)
            if len(attempts) == 2:
                raise OSError("disk error")
        return original(path, dest)

    monkeypatch.setattr(Path, "replace", interrupt)
    with pytest.raises(OSError, match="disk error"):
        publish(tmp_path, run, stage, "train", False)
    assert (run / "restored.json").exists()
    assert all(p.read_text() == "old" for p in (tmp_path / "models").iterdir())


def test_exclusive_updates_and_recovery(tmp_path):
    history = tmp_path / "data/updates"
    with exclusive(history):
        assert update.main(["--prices"], tmp_path) == 1
    write(history, "test/pending.json", "{}")
    assert update.main(["--train"], tmp_path) == 1
    assert update.main(["--rollback"], tmp_path) == 0


@pytest.mark.parametrize("args", [["--prices", "--train"], ["--train", "--from-snapshots"],
                                  ["--rollback", "--component", "ssd"], ["--status", "--check"]])
def test_invalid_flags_are_rejected(args):
    with pytest.raises(SystemExit):
        update.arguments(args)
