import pytest

from ml.base import Component
from ml.evaluate import evaluate


def test_family_validation_keeps_related_models_together():
    spec = Component("example", ("score",), (), list, str, lambda name: name[0])
    rows = [dict(model=name, score=i+1, market_price_pkr=price)
            for i, (name, price) in enumerate(zip(["a", "ax", "b", "c", "d"], [5, 7, 30, 40, 50]))]
    winner, metrics, pred = evaluate(spec, rows)
    assert winner in {"simple", "multiple", "ridge"}
    assert pred["family"]["median"][:2].tolist() == [40, 40]
    assert pred["family"]["simple"][:2] == pytest.approx([10, 20])
    assert pred["model"]["median"][0] == 35
    assert len(metrics["model"]) == 4
    with pytest.raises(ValueError, match="unique"):
        evaluate(spec, rows + rows[:1])
