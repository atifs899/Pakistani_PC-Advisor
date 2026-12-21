from types import SimpleNamespace

import pytest

from recommendation.build import USAGES, recommend_build, utility
from recommendation.engine import CpuAdvisor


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


@pytest.mark.parametrize("usage", USAGES)
@pytest.mark.parametrize("use_ml", [True, False])
def test_automatic_reserve_at_compatible_floor(usage, use_ml):
    data = catalog()
    data["ram"].specs["kit"]["modules"] = "unknown"
    floor = 100 if USAGES[usage].min_vram else 70
    for extra in (-1, 0, 1, 50):
        budget = floor + extra
        result = recommend_build(data, budget, usage, reserve=None, use_ml=use_ml)
        assert bool(result["parts"]) == (extra >= 0)
        assert result["reserve"] == min(budget // 6, max(0, extra))
        assert result["minimum"] == floor + result["reserve"]
        assert result["subtotal"] + result["reserve"] <= budget
    fixed = recommend_build(data, floor, usage, reserve=1, use_ml=use_ml)
    assert not fixed["parts"] and fixed["minimum"] == floor + 1


@pytest.mark.parametrize("usage", ["Office & study", "Programming", "Gaming"])
def test_step_down_to_8gb_desktop_memory(usage):
    data = catalog()
    ram = data["ram"]
    ram.specs["basic"] = dict(ram.specs["kit"], capacity_gb=8, modules="unknown")
    ram.listings.append(dict(ram.listings[-1], model="basic", product_url="basic", price_pkr=10))
    budget = 90 if usage == "Gaming" else 60
    assert recommend_build(data, budget, usage, reserve=None)["parts"]["ram"].specs["capacity_gb"] == 8
    assert recommend_build(data, 200, usage, reserve=None)["parts"]["ram"].specs["capacity_gb"] == 16
    assert not recommend_build(data, budget, usage, reserve=None, hidden={"basic"})["parts"]
    ram.specs["basic"]["capacity_gb"] = 4
    assert not recommend_build(data, budget, usage)["parts"]
    ram.specs["basic"]["capacity_gb"] = 8
    for form, count in [("DIMM", "4"), ("SO-DIMM", "unknown"), ("Unspecified", "unknown")]:
        ram.specs["basic"].update(form_factor=form, modules=count)
        assert not recommend_build(data, budget, usage, reserve=None)["parts"]


def test_gaming_entry_configuration_and_creative_minimums():
    data = catalog()
    data["ram"].specs["kit"]["capacity_gb"] = 8
    card = data["gpu"].specs["entry"]
    card["vram_gb"] = 4
    assert recommend_build(data, 100, "Gaming")["parts"]["gpu"].specs["vram_gb"] == 4
    card["vram_gb"] = 3
    assert not recommend_build(data, 100, "Gaming")["parts"]
    for usage, vram in [("Video editing", 6), ("3D rendering", 8)]:
        assert USAGES[usage].min_ram == 16 and USAGES[usage].min_vram == vram
        assert utility("ram", data["ram"].specs["kit"], USAGES[usage]) is None
        assert utility("gpu", dict(card, vram_gb=vram - 1), USAGES[usage]) is None


def test_only_office_caps_cpu_performance():
    cpu = catalog()["cpu"].specs["AMD Ryzen 5 7600"]
    for name in ("Gaming", "Programming", "Office & study"):
        profile = USAGES[name]
        faster = utility("cpu", cpu, profile)
        slower = utility("cpu", dict(cpu, blender_score=150), profile)
        assert (faster > slower) == (name != "Office & study")


@pytest.mark.parametrize("usage, floor", [("Gaming", 100), ("Programming", 70)])
@pytest.mark.parametrize("use_ml", [False, True])
def test_storage_fallback_and_upgrade_after_reserve(usage, floor, use_ml):
    data = catalog()
    ssd = data["ssd"]
    for size, price in [(240, 1), (256, 5), (1024, 15)]:
        name = str(size)
        ssd.specs[name] = dict(ssd.specs["drive"], capacity_gb=size)
        ssd.listings.append(dict(ssd.listings[0], model=name, price_pkr=price, product_url=name))
    # A competing gaming CPU upgrade must not keep the build on 256 GB.
    cpu = data["cpu"]
    cpu.specs["fast"]["blender_score"] = 500
    cpu.listings[1]["price_pkr"] = 35

    def build(parts_budget, hidden=()):
        return recommend_build(data, parts_budget + 10, usage, reserve=10, use_ml=use_ml, hidden=hidden)

    assert not build(floor - 6)["parts"]
    for offset, size in [(-5, 256), (-1, 256), (0, 512), (50, 1024)]:
        result = build(floor + offset)
        assert result["minimum"] == floor + 5
        assert result["parts"]["ssd"].specs["capacity_gb"] == size
    assert build(floor, {"drive10"})["parts"]["ssd"].specs["capacity_gb"] == 256
    assert build(floor + 50, {"drive10", "drive12", "1024"})["parts"]["ssd"].specs["capacity_gb"] == 256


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


def test_ml_value_can_change_a_close_choice_without_raising_the_total():
    data = catalog()
    cpu = data["cpu"]
    cpu.specs["fast"]["blender_score"] = 201
    data["cpu"] = CpuAdvisor(cpu.listings, lambda n: 60 if n != "fast" else 50,
                             cpu.specs.values())
    original = recommend_build(data, 130, "Gaming", reserve=10, allow_used=False, use_ml=False)
    assisted = recommend_build(data, 130, "Gaming", reserve=10, allow_used=False)
    assert original["parts"]["cpu"].offer["model"] == "fast"
    assert assisted["parts"]["cpu"].bonus == 1
    assert assisted["changed"] == ["cpu"]
    assert -1 < assisted["performance_delta"] < 0
    assert assisted["subtotal"] == 100 < assisted["baseline_subtotal"] == original["subtotal"]
    assert assisted["minimum"] == original["minimum"]


def test_no_bonus_for_used_or_missing_prices_and_no_overspending():
    data = catalog()
    gpu = data["gpu"]
    gpu.build_estimate = lambda name, brand: (999999, "general", 16)
    result = recommend_build(data, 120, "Gaming")
    assert result["parts"]["gpu"].bonus == 0
    assert result["parts"]["ram"].bonus == 0
    assert not result["changed"]
    cpu = data["cpu"]
    cpu.specs["fast"]["blender_score"] = 200
    cpu.build_estimate = lambda n, brand: (1000 if n == "fast" else 30, "general", 20)
    result = recommend_build(data, 200, "Gaming")
    assert result["parts"]["cpu"].price == 30
    assert result["subtotal"] == result["baseline_subtotal"]
