import pytest

from preprocessing.ram import conflicting_specs, integrate, ram_model


KIT = "DDR5 32GB 6000 MT/s DIMM (2x16GB) CL30"


@pytest.mark.parametrize("layout", ["2x16GB", "16GBx2", "16 x 2", "2×16GB"])
def test_memory_kit(layout):
    assert ram_model(f"Desktop 32GB ({layout}) DDR5 6000MHz C30") == KIT
    assert ram_model(KIT) == KIT
    assert not conflicting_specs(KIT, "DDR5 32GB 6000MHz")
    assert conflicting_specs(KIT, KIT.replace("2x16", "1x32"))


@pytest.mark.parametrize("title", ["DDR4 3200MHz 8GB 16GB", "DDR5 16GB 6000MHz ECC",
                                   "DDR5 64GB 6000MHz (2x16GB)", "DDR5 16GB 6000MHz Motherboard",
                                   "DDR5 6000MHz", "DDR5 32GB 5600MHz 6000MHz"])
def test_reject_uncertain_ram(title):
    assert not ram_model(title)


def test_laptop_and_missing_fields():
    assert ram_model("8GB DDR4-3200 non-ECC Laptop SO-DIMM") == "DDR4 8GB 3200 MT/s SO-DIMM"
    assert ram_model("8GB DDR4-3200") == "DDR4 8GB 3200 MT/s Unspecified"


def test_balance_retailers():
    def offer(store, price, condition="unknown"):
        return dict(store=store, model=KIT, price_pkr=price, status="candidate",
                    condition=condition, flags="")
    row, = integrate([offer("a", 100), offer("a", 200), offer("b", 250), offer("c", 1, "used")])
    assert row["market_price_pkr"] == 200
    assert row["stores"] == 2
