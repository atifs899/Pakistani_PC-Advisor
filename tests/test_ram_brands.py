from preprocessing.ram import by_brand
from preprocessing.ram_brands import identity


def test_retail_labels():
    assert identity("G-Skill TridentZ Royal DDR4") == ("G.Skill", "Trident Z Royal")
    assert identity("T-Force Delta RGB") == ("TeamGroup", "T-Force Delta")
    assert identity("ADATA XPG Lancer Blade RGB") == ("XPG", "Lancer Blade")
    assert identity("LEXAR 8GB with Samsung chips") == ("Lexar", "")
    assert identity("Generic Samsung chips") == ("", "")


def test_separate_brand_targets():
    rows = [dict(model="DDR4 8GB 3200 MT/s DIMM", brand=b, store="a",
                 status="candidate", condition="unknown", flags="", price_pkr=p)
            for b, p in [("Lexar", 100), ("Lexar", 120), ("Ease", 80), ("", 20)]]
    assert {r["brand"]: r["market_price_pkr"] for r in by_brand(rows)} == {"Ease": 80, "Lexar": 110}
