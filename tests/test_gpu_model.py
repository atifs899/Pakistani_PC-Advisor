import numpy as np

from ml.base import candidates
from ml.components import COMPONENTS
from ml.components.gpu import GPU, family


def test_gpu_family_and_normalization():
    assert family("RTX 5060 TI 16GB") == family("RTX 5060 8GB")
    assert family("RX 9070 XT 16GB") == "RX 9070"
    assert GPU.normalize("Nvidia RTX 3060 Ti 8GB") == "RTX 3060 TI 8GB"
    assert GPU.normalize("RTX 3060") == ""


def test_only_gpu_adds_log_estimators():
    assert set(candidates(COMPONENTS["cpu"])) == {"simple", "multiple", "ridge"}
    X = GPU.matrix([dict(blender_score=i*1000, generation=3, vram_gb=8, series="RTX")
                    for i in range(1, 5)])
    for name in ("log_multiple", "log_ridge"):
        reg = candidates(GPU)[name].fit(X, [50000, 80000, 100000, 140000])
        assert np.all(reg.predict(X) > 0)
