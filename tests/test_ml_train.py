import csv
import json

import pytest

from ml.base import Component
from ml.components import COMPONENTS
from ml.predict import predict_price
from ml.train import train


def test_train_reload_predict_and_report(tmp_path, monkeypatch):
    rows = [dict(model=f"p{i}", speed=i, market_price_pkr=100*i) for i in range(1, 8)]
    component = Component("demo", ("speed",), (), lambda: rows, str.lower, str)
    monkeypatch.setitem(COMPONENTS, "demo", component)
    result = train(component, tmp_path)
    assert result["metrics"]["family"][result["winner"]]["mae"] < 1
    metadata = json.loads((tmp_path / "demo_model.json").read_text())
    assert metadata["features"] == ["speed"]
    with (tmp_path / "demo_validation.csv").open(encoding="utf-8-sig") as file:
        assert len(list(csv.DictReader(file))) == 7
    assert predict_price("demo", "P4", folder=tmp_path) == 400
    assert predict_price("demo", "new", features={"speed": 8}, folder=tmp_path) == 800
    with pytest.raises(ValueError, match="No exact"):
        predict_price("demo", "P4X", folder=tmp_path)
