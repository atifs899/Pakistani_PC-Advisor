from ui.catalog import CATEGORIES, difference, offer_link, price, snapshot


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
