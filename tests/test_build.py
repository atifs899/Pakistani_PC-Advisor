from types import SimpleNamespace

import pytest

from recommendation.build import recommend_build


def catalog():
    result = {k: SimpleNamespace(specs={}, listings=[]) for k in ("cpu", "gpu", "ram", "ssd", "motherboard")}

    def add(kind, model, price, condition="unknown", **spec):
        result[kind].specs[model] = dict(model=model, **spec)
        result[kind].listings.append(dict(model=model, price_pkr=price, status="candidate",
                                          condition=condition, store="test", flags="",
                                          product_url=model + str(price), availability="in_stock"))

    add("motherboard", "board", 10, socket="AM5", chipset="B650", ddr="DDR5")
    add("motherboard", "wrong board", 1, socket="AM4", chipset="B450", ddr="DDR4")
    add("cpu", "AMD Ryzen 5 7600", 30, socket="AM5", blender_score=200, runs=4)
    add("cpu", "fast", 50, socket="AM5", blender_score=220, runs=4)
    add("ram", "wrong", 1, ddr="DDR4", form_factor="DIMM", capacity_gb=64, modules="2")
    add("ram", "mobile", 1, ddr="DDR5", form_factor="SO-DIMM", capacity_gb=64, modules="2")
    add("ram", "kit", 20, ddr="DDR5", form_factor="DIMM", capacity_gb=16, modules="2")
    add("gpu", "entry", 30, vram_gb=8, blender_score=500, runs=3)
    add("gpu", "fast card", 50, "used", vram_gb=12, blender_score=1500, runs=3)
    add("ssd", "drive", 10, interface="NVMe", form_factor="M.2 2280", capacity_gb=512)
    add("ssd", "drive", 12, interface="NVMe", form_factor="M.2 2280", capacity_gb=512)
    return result


def test_total_budget_includes_reserve_and_competing_upgrades():
    data = catalog()
    result = recommend_build(data, 130, "Gaming", reserve=10)
    assert result["subtotal"] == 120
    assert result["parts"]["motherboard"].price == 10
    assert result["parts"]["gpu"].offer["model"] == "fast card"
    assert result["parts"]["ram"].offer["model"] == "kit"
    assert result["minimum"] == 110
    assert not recommend_build(data, 109, "Gaming", reserve=10)["parts"]
    assert recommend_build(data, 110, "Gaming", reserve=10)["subtotal"] == 100


def test_pinned_board_is_required():
    data = catalog()
    with pytest.raises(ValueError, match="No eligible motherboard"):
        recommend_build(data, 200, "Gaming", motherboard="wrong board")
    result = recommend_build(data, 200, "Gaming", motherboard="board")
    assert result["parts"]["motherboard"].offer["model"] == "board"


def test_recalculate_after_exclusions():
    result = recommend_build(catalog(), 120, "Gaming", hidden={"drive10"}, allow_used=False)
    assert result["parts"]["ssd"].price == 12
    assert result["parts"]["gpu"].offer["model"] == "entry"
    data = catalog()
    data["gpu"].listings[0]["availability"] = "out_of_stock"
    data["gpu"].listings[1]["flags"] = "url_model_conflict"
    with pytest.raises(ValueError, match="GPU"):
        recommend_build(data, 120, "Gaming")


def test_integrated_graphics_and_invalid_reserve():
    data = catalog()
    del data["gpu"]
    result = recommend_build(data, 120, "Programming")
    assert "gpu" not in result["parts"]
    assert result["parts"]["cpu"].offer["model"] == "AMD Ryzen 5 7600"
    with pytest.raises(ValueError, match="reserve"):
        recommend_build(data, 100, "Programming", reserve=100)
