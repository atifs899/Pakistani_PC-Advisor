import numpy as np
import pytest

from ml.base import Component, candidates
from ml.components.cpu import CPU


def test_family_preserves_tier_and_groups_suffixes():
    assert CPU.family("AMD Ryzen 5 5600X3D") == "AMD Ryzen 5 5600"
    assert CPU.family("Intel Core i5-12400F") == "Intel Core i5-12400"
    assert CPU.family("Intel Core Ultra 7 270K PLUS") == "Intel Core Ultra 7 270"


def test_shared_pipeline_accepts_other_feature_schemas():
    spec = Component("test", ("size", "speed"), ("type",), list, str, str)
    data = spec.matrix([dict(size=i, speed=100, type=str(i % 2)) for i in range(8)])
    new = spec.matrix([dict(size=8, speed=100, type="new")])
    for estimator in candidates(spec).values():
        assert np.isfinite(estimator.fit(data, np.arange(8)).predict(new)).all()
    with pytest.raises(ValueError):
        spec.matrix([dict(size=float("nan"), speed=5, type="new")])
