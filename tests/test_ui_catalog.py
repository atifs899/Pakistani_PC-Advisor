from types import SimpleNamespace

from ui.builder import shopping_list
from ui.catalog import CATEGORIES, difference, offer_link, price, snapshot


def test_saved_list_has_store_prices_links_and_separate_reserve():
    offer = dict(store="pakbyte", raw_product_name="Desktop 8 GB", observed_utc="2026-12-16T12:00:00+00:00",
                 product_url="https://example.org/item")
    item = SimpleNamespace(kind="ram", price=15000, offer=offer)
    result = dict(usage="Programming", budget=20000, parts={"ram": item}, subtotal=15000, reserve=3000)
    text = shopping_list(result)
    assert "PakByte | Rs. 15,000 | 16 Dec 2026" in text and offer["product_url"] in text
    assert "Reserve Rs. 3,000" in text and "Planned total Rs. 18,000" in text
    offer["product_url"] = "javascript:alert(1)"
    assert "Link unavailable" in shopping_list(result)


def test_active_categories():
    assert [k for k, c in CATEGORIES.items() if c.loader] == ["cpu", "gpu", "ram", "motherboard", "ssd"]
    assert all(c.details and c.sources for c in CATEGORIES.values() if c.loader)


def test_price_and_fallbacks():
    assert price(None) == "Unavailable"
    assert difference(-1234) == "Rs. 1,234 above estimate"
    assert difference(0) == "At estimate"
    assert offer_link("javascript:alert(1)") is None
    assert offer_link("https://example.org/item") == "https://example.org/item"
    assert snapshot([{"observed_utc": "2026-12-15T21:21:00+00:00"}]) == "16 Dec 2026"
    assert snapshot([{"observed_utc": f"2026-12-{day}T02:00:00+00:00"} for day in (19, 16)]) == "16–19 Dec 2026"
