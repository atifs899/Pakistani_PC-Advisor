import pytest

from preprocessing.audit_cpu import audit, latest, model
from scrapers.stores.cpu import CATALOGS


@pytest.mark.parametrize("name, expected", [
    ("AMD Ryzen™ 7 7800X 3D Chip", "AMD Ryzen 7 7800X3D"),
    ("AMD Ryzen 9 9950X3D2 Dual Edition", "AMD Ryzen 9 9950X3D2"),
    ("Intel Core Ultra 5 Processor 250K Plus", "Intel Core Ultra 5 250K PLUS"),
    ("Core i5 12400F", "Intel Core i5-12400F"),
    ("i5-12400", "Intel Core i5-12400"),
])
def test_model(name, expected):
    assert model(name) == expected


def listing(store="techmatched", price=30000, **changes):
    return dict(dict(store=store, price_pkr=str(price), condition="unknown",
                     raw_product_name="Ryzen 5 5600 Tray", build_only="False",
                     availability="in_stock", product_url=CATALOGS[store].url+"ryzen-5-5600"), **changes)


def test_hold_conflicts_and_exclude_systems():
    rows, summary = audit([
        listing(raw_product_name="Ryzen 5 5600X"),
        listing("pakbyte", raw_product_name="Mini PC Core i5 1145G7"),
        listing("czone", build_only="True"),
        listing("buyerspk", availability="cart_enabled"),
    ])
    assert [r["status"] for r in rows] == ["review", "exclude", "exclude", "review"]
    assert rows[0]["flags"] == "url_model_conflict"
    assert len(summary) == 2


def test_outlier_and_duplicate():
    rows, _ = audit([listing(), listing("parastech"), listing("pakbyte", 60000)])
    assert rows[2]["flags"] == "check_price"
    rows, _ = audit([listing(), listing()])
    assert all("duplicate_url" in row["flags"] for row in rows)


def test_ignore_old_snapshots_and_retired_store(tmp_path, monkeypatch):
    monkeypatch.setattr("preprocessing.audit_cpu.CATALOGS", ["czone"])
    for store, date in [("czone", 1), ("czone", 2), ("amdhouse", 3)]:
        (tmp_path / f"{store}_cpu_{date}.csv").write_text(f"store\n{store}\n")
    assert list(latest(tmp_path)) == [{"store": "czone", "snapshot": "czone_cpu_2.csv"}]
