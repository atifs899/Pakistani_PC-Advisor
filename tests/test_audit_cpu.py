import pytest

from preprocessing.audit_cpu import audit, latest, model
from recommendation.cpu import top_three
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


def test_rank_and_replace_unavailable_offer():
    raw = [
        listing("czone", 18000, availability="out_of_stock"),
        listing("buyerspk", 20000, condition="used"),
        listing("pakbyte", 21000, availability="unknown"),
        listing("techmatched", 22000, raw_product_name="Ryzen 5 5600 Box"),
        listing("parastech", 23000),
        listing("junaidtech", 17000, build_only="True"),
    ]
    rows, _ = audit(raw)
    ranked = list(top_three(rows))
    assert [r["store"] for r in ranked] == ["buyerspk", "pakbyte", "techmatched"]
    assert ranked[0]["condition"] == "used"
    assert ranked[2]["packaging"] == "box"
    replacement = list(top_three(rows, [ranked[0]["product_url"]]))
    assert [r["price_pkr"] for r in replacement] == ["21000", "22000", "23000"]
    rows[1]["availability"] = "out_of_stock"
    assert list(top_three(rows)) == replacement


def test_title_is_authoritative_and_url_is_preserved():
    offer = listing(raw_product_name="Ryzen 5 5600X")
    rows, _ = audit([offer, listing("pakbyte")])
    ranked = list(top_three(rows))
    assert [r["rank"] for r in ranked] == [1, 1]
    assert ranked[1]["model"] == "AMD Ryzen 5 5600X"
    assert ranked[1]["url_model_mismatch"]
    assert ranked[1]["product_url"] == offer["product_url"]
