from dataclasses import replace
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from recommendation.engine import CpuAdvisor
from ui.catalog import CATEGORIES

CPU = "AMD Ryzen 5 5600"
OTHER = "AMD Ryzen 5 5600X"


@pytest.fixture
def app(monkeypatch, tmp_path):
    def listing(name, amount):
        return dict(model=name, price_pkr=str(amount), product_url=f"https://example.org/{amount}",
                    store="czone", availability="in_stock", status="candidate", flags="",
                    condition="unknown", packaging="tray", observed_utc="2026-12-16T07:00:00+00:00")

    offers = [listing(CPU, n) for n in (32000, 33000, 33500, 35000)]
    offers.append(listing(OTHER, 34000))
    advisor = CpuAdvisor(offers, None)
    source = tmp_path / "snapshot"
    source.touch()
    monkeypatch.setitem(CATEGORIES, "cpu", replace(CATEGORIES["cpu"], loader=lambda: advisor,
                                                 sources=(source,)))
    return AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()


def submit(app):
    next(b for b in app.button if b.label == "Compare prices").click().run()
    assert not app.exception


def test_unavailable_estimate_and_model_switch(app):
    assert not app.exception
    assert [t.label for t in app.tabs] == ["Store offers", "Similar CPUs", "Best value"]
    assert app.button(key="category_gpu").disabled
    assert len(app.get("link_button")) == 3
    app.selectbox[0].select(OTHER)
    submit(app)
    assert app.session_state["query_cpu"] == (OTHER, None)
    assert len(app.get("link_button")) == 1
    assert any("benchmark" in i.value for i in app.info)


def test_budget_hide_restore_and_empty_results(app):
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
