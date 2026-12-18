import pytest

from preprocessing.gpu import gpu_model, integrate
from preprocessing.gpu_scores import SCENES, run_score, VERSION


@pytest.mark.parametrize("title,expected", [
    ("Gigabyte GeForce RTX™ 5060Ti 16GB GDDR7 28Gbps", "RTX 5060 TI 16GB"),
    ("MSI RTX 5060 Ti 8G OC", "RTX 5060 TI 8GB"),
    ("RTX 4070 Ti SUPER 16GB", "RTX 4070 TI SUPER 16GB"),
    ("AMD Radeon RX 7900XTX 24GB", "RX 7900 XTX 24GB"),
    ("RTX 3060 8GB/12GB", ""),
    ("RTX 4060 Laptop GPU 8GB", ""),
    ("RTX 5070 28Gbps", ""),
    ("RTX 5070 12GB bracket", ""),
])
def test_variants(title, expected):
    assert gpu_model(title) == expected


def test_only_complete_single_device_runs():
    scenes = [dict(scene={"label": label}, blender_version={"label": VERSION},
                   stats={"samples_per_minute": 100},
                   device_info={"device_type": "OPTIX", "compute_devices": [
                       {"name": "NVIDIA GeForce RTX 4060 Ti", "type": "OPTIX"}]})
              for label in SCENES]
    assert run_score(scenes) == ("RTX 4060 TI", 300)
    scenes[0]["device_info"]["compute_devices"] *= 2
    assert run_score(scenes) is None


def test_vram_variants_share_only_chip_benchmark():
    scores = [dict(chip="RTX 5060 TI", blender_version=VERSION, runs=20, blender_score=4000)]
    rows = [dict(model=f"RTX 5060 TI {gb}GB", status="candidate", store="a", condition=state,
                 flags="", price_pkr=price) for gb, price, state in [
                     (8, 80000, "unknown"), (16, 125000, "unknown"), (8, 30000, "used")]]
    result = list(integrate(rows, scores))
    assert {x["vram_gb"]: x["market_price_pkr"] for x in result} == {8: 80000, 16: 125000}
    assert all(r["blender_score"] == 4000 for r in result)
