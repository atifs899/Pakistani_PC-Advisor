from dataclasses import replace
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from recommendation.engine import CpuAdvisor, GpuAdvisor, RamAdvisor
from preprocessing.ram import profile
from recommendation.ssd import SsdAdvisor
from recommendation.motherboard import BoardAdvisor
from preprocessing.motherboard import parse as parse_board
from preprocessing.ssd import parse
from ui.catalog import CATEGORIES

CPU = "AMD Ryzen 5 5600"
OTHER = "AMD Ryzen 5 5600X"


@pytest.fixture
def app(monkeypatch, tmp_path):
    def listing(name, amount):
        return dict(model=name, raw_product_name=name, price_pkr=str(amount), product_url=f"https://example.org/{amount}",
                    store="czone", availability="in_stock", status="candidate", flags="",
                    condition="unknown", packaging="tray", observed_utc="2026-12-16T07:00:00+00:00")

    offers = [listing(CPU, n) for n in (32000, 33000, 33500, 35000)]
    offers.append(listing(OTHER, 34000))
    advisor = CpuAdvisor(offers, None, [dict(model=CPU, socket="AM4", blender_score=150, runs=4),
                                       dict(model=OTHER, socket="AM4", blender_score=160, runs=4)])
    source = tmp_path / "snapshot"
    source.touch()
    monkeypatch.setitem(CATEGORIES, "cpu", replace(CATEGORIES["cpu"], loader=lambda: advisor,
                                                 sources=(source,)))
    card = dict(listing("RTX 5060 TI 16GB", 225000), raw_product_name="MSI RTX 5060 Ti 16GB")
    del card["packaging"]
    gpu = GpuAdvisor([card], lambda name: 220000,
                     [dict(model=card["model"], vram_gb=16, blender_score=3000, runs=5)])
    monkeypatch.setitem(CATEGORIES, "gpu", replace(CATEGORIES["gpu"], loader=lambda: gpu,
                                                 sources=(source,)))
    name = CATEGORIES["ram"].default
    ddr4 = "DDR4 16GB 3200 MT/s DIMM (2x8GB)"
    ram = RamAdvisor([dict(listing(name, 50000), brand="Lexar"),
                      dict(listing(ddr4, 31000), brand="ADATA")], lambda name: 51000,
                     [profile(name), profile(ddr4)])
    monkeypatch.setitem(CATEGORIES, "ram", replace(CATEGORIES["ram"], loader=lambda: ram,
                                                 sources=(source,)))
    board_name = CATEGORIES["motherboard"].default
    board = BoardAdvisor([listing(board_name, 20000)], lambda n: 21000, [parse_board(board_name)])
    monkeypatch.setitem(CATEGORIES, "motherboard", replace(CATEGORIES["motherboard"],
                                                          loader=lambda: board, sources=(source,)))
    drives = [CATEGORIES["ssd"].default] * 4 + ["Lexar NM620 1TB NVMe M.2 2280"]
    items = [dict(listing(n, 40000 + i), raw_product_name=n) for i, n in enumerate(drives)]
    ssd = SsdAdvisor(items, lambda name: 45000, [dict(parse(n), model=n) for n in drives])
    monkeypatch.setitem(CATEGORIES, "ssd", replace(CATEGORIES["ssd"], loader=lambda: ssd,
                                                 sources=(source,)))
    return AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()


def submit(app):
    next(b for b in app.button if b.label == "Compare prices").click().run()
    assert not app.exception


def test_unavailable_estimate_and_model_switch(app):
    app.button(key="category_cpu").click().run()
    assert not app.exception
    assert [t.label for t in app.tabs] == ["Store offers", "Similar CPUs", "Best value"]
    assert not app.button(key="category_ssd").disabled
    assert len(app.get("link_button")) == 3
    app.selectbox[0].select(OTHER)
    submit(app)
    assert app.session_state["query_cpu"] == (OTHER, None)
    assert len(app.get("link_button")) == 1
    assert any("benchmark" in i.value for i in app.info)


def test_budget_hide_restore_and_empty_results(app):
    app.button(key="category_cpu").click().run()
    app.number_input[0].set_value(33000)
    submit(app)
    assert len(app.get("link_button")) == 2
    app.button(key="hide_exact_1").click().run()
    assert len(app.get("link_button")) == 1
    next(b for b in app.button if b.label.startswith("Restore")).click().run()
    assert len(app.get("link_button")) == 2
    app.number_input[0].set_value(10000)
    submit(app)
    assert not app.get("link_button")
    assert any("No matching" in i.value for i in app.info)
    assert any("Rs. 22,000 over" in i.value for i in app.info)
    next(b for b in app.button if b.label == "Show offers without a budget").click().run()
    assert app.number_input[0].value is None and len(app.get("link_button")) == 3


def test_memory_configuration(app):
    app.button(key="category_ram").click().run()
    assert not app.exception
    assert app.selectbox(key="selection_ram").value == CATEGORIES["ram"].default
    app.selectbox(key="filter_brand").select("Lexar").run()
    assert not app.exception
    assert any("Limited brand" in item.value for item in app.info)
    assert app.selectbox(key="filter_capacity_gb").options == ["Any", "32 GB"]
    assert app.tabs[1].label == "Similar RAM"
    assert len(app.get("link_button")) == 1
    app.number_input[0].set_value(45000)
    submit(app)
    assert not app.get("link_button")


def test_ssd_filters_hide_and_budget(app):
    app.button(key="category_ssd").click().run()
    assert not app.exception
    assert app.tabs[1].label == "Similar SSDs"
    app.button(key="hide_exact_1").click().run()
    assert app.button(key="hide_exact_3")
    app.selectbox(key="ssd_filter_brand").select("Samsung").run()
    app.selectbox(key="ssd_filter_series").select("990 PRO").run()
    app.selectbox(key="ssd_filter_brand").select("Lexar").run()
    assert app.selectbox(key="ssd_filter_series").value == "All Series"
    assert app.selectbox(key="selection_ssd").value.startswith("Lexar NM620")
    app.number_input[0].set_value(30000)
    submit(app)
    assert not app.get("link_button")


def test_board_search(app):
    app.button(key="category_motherboard").click().run()
    assert not app.exception and not app.error
    assert app.selectbox(key="selection_motherboard").value == CATEGORIES["motherboard"].default
    assert app.tabs[1].label == "Same chipset"
    app.selectbox(key="motherboard_filter_ddr").select("DDR4").run()
    assert len(app.get("link_button")) == 1


def test_auto_reserve_can_be_overridden_and_cleared(app):
    assert app.number_input(key="build_reserve").value is None
    app.number_input(key="build_budget").set_value(350000).run()
    assert len(app.get("link_button")) == 5
    assert "Auto reduced" in app.warning[0].value
    app.number_input(key="build_reserve").set_value(50000).run()
    assert "Parts fit" in app.warning[0].value and not app.get("link_button")
    next(b for b in app.button if b.label == "Use automatic reserve").click().run()
    assert app.number_input(key="build_reserve").value is None
    assert len(app.get("link_button")) == 5
    app.number_input(key="build_reserve").set_value(0).run()
    assert len(app.get("link_button")) == 5 and not app.warning
    app.number_input(key="build_reserve").set_value(None).run()
    assert "Auto reduced" in app.warning[0].value


def test_combined_build_budget_and_replacement(app):
    assert app.session_state["category"] == "build"
    assert app.button[0].key == "category_build"
    assert not app.exception and not app.error
    assert app.warning and not app.get("link_button")
    app.number_input(key="build_budget").set_value(410000).run()
    assert len(app.get("link_button")) == 5
    assert app.toggle(key="build_ml").value
    assert any("ML bonus" in c.value for c in app.caption)
    assert any("4 of 5" in c.value for c in app.caption)
    app.toggle(key="build_ml").set_value(False).run()
    assert not any("ML bonus" in c.value for c in app.caption)
    assert any("Performance ranking" in c.value for c in app.caption)
    app.selectbox(key="build_board").select(CATEGORIES["motherboard"].default).run()
    assert not app.error
    app.button(key="replace_cpu").click().run()
    assert app.session_state["build_hidden"]
    app.button(key="restore_build").click().run()
    assert not app.session_state["build_hidden"]
    app.button(key="category_cpu").click().run()
    app.button(key="category_build").click().run()
    assert app.number_input(key="build_budget").value == 410000
    assert not app.toggle(key="build_ml").value
    app.number_input(key="build_reserve").set_value(410000).run()
    assert app.error and not app.get("link_button")


def test_switch_between_independent_catalogs(app):
    app.button(key="category_cpu").click().run()
    app.number_input[0].set_value(33000)
    submit(app)
    app.button(key="category_gpu").click().run()
    assert not app.exception
    assert app.selectbox[0].value == "RTX 5060 TI 16GB"
    assert app.number_input[0].value is None
    assert len(app.get("link_button")) == 1
    app.button(key="category_cpu").click().run()
    assert app.selectbox[0].value == CPU
    assert app.number_input[0].value == 33000
