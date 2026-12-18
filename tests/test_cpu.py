import json
from unittest.mock import Mock

import pytest

from scrapers import cpu
from scrapers.stores.cpu import CATALOGS, parse_page


PARAS = """
<main><li class="product instock">
<a href="/cpu/5600"><h2 class="woocommerce-loop-product__title">Ryzen 5 5600</h2></a>
<div class="price"><del><span class="amount">₨ 47,000</span></del>
<ins><span class="amount">₨ 45,000</span></ins></div>
</li></main>"""

DAD = """
<div class="pcard-body"><h3><a href="/products/5600">Ryzen 5 5600</a></h3>
<div class="pcard-foot"><span class="price"><s>Was Rs 62,000</s>
<span class="sr-only">Now</span>Rs 53,500</span></div></div>"""


@pytest.mark.parametrize("store,html,price,state", [
    ("parastech", PARAS, 45000, "in_stock"),
    ("dadducharger", DAD, 53500, "unknown"),
    ("buyerspk", """
    <section class="product-card"><h3 class="product-card_title">
    <a href="/products/5600">Ryzen 5 5600</a></h3>
    <div class="price">Rs.22,500.00</div><button>Add To Cart</button></section>
    """, 22500, "cart_enabled"),
    ("pakbyte", """
    <div class="product-list--collection"><div class="product-item">
    <a class="product-item__title" href="/products/5600">Ryzen 5 5600</a>
    <span class="price"><span class="visually-hidden">Sale price</span>Rs.59,990.00</span>
    <span class="inventory">Sold out</span></div></div>
    """, 59990, "out_of_stock"),
    ("junaidtech", """
    <div class="listing-grid"><div class="product-card-2">
    <a class="product-title" href="/product/5600">Ryzen 5 5600</a>
    <div class="product-price">Rs. 11,999</div><button disabled>Add To Cart</button>
    </div></div><button class="load-more-btn">Load More</button>
    """, 11999, "unknown"),
    ("techmatched", """
    <ul class="catalog__grid"><article class="tm-product-card">
    <h2 class="tm-product-card__title"><a href="/product/5600">Ryzen 5 5600</a></h2>
    <ins class="tm-price__now"><span class="screen-reader-text">Sale price:</span>
    <small>Rs</small>150,000</ins><span class="tm-badge">In stock</span>
    </article></ul>
    """, 150000, "in_stock"),
])
def test_store_cards(store, html, price, state):
    rows, _, warnings = parse_page(store, html)
    assert bool(warnings) == (store == "junaidtech")
    row, = rows
    assert row["raw_product_name"] == "Ryzen 5 5600"
    assert row["price_pkr"] == price
    assert row["availability"] == state
    assert row["product_url"].startswith("https://")


def test_stock_by_handle_across_chunks():
    parts = ['{"variantId":"abc","handle":"56', '00","available":false}']
    scripts = "".join(f"<script>self.__next_f.push({json.dumps([1, p])})</script>" for p in parts)
    rows, _, _ = parse_page("dadducharger", DAD + scripts)
    assert rows[0]["availability"] == "out_of_stock"


def test_invalid_price_never_uses_old_price():
    rows, _, warnings = parse_page("parastech", PARAS.replace("45,000", "call"))
    assert warnings and not rows


def test_build_only_offer_is_flagged():
    assert "amdhouse" not in CATALOGS
    rows, _, warnings = parse_page("parastech", PARAS.replace("Ryzen", "Build only Ryzen"))
    assert not warnings
    assert rows[0]["build_only"]


def test_no_cards():
    with pytest.raises(ValueError, match="no product cards"):
        parse_page("buyerspk", "<html>Access denied</html>")


def mock_pages(monkeypatch, *pages):
    fetch = Mock(side_effect=pages)
    monkeypatch.setattr(cpu, "fetch", fetch)
    monkeypatch.setattr(cpu.time, "sleep", lambda _: None)
    return fetch


def test_disallowed_catalog(monkeypatch):
    fetch = mock_pages(monkeypatch, "User-agent: *\nDisallow: /collections/")
    with pytest.raises(ValueError, match="excludes"):
        cpu.crawl("dadducharger", 2, None)
    assert fetch.call_count == 1


def test_pagination_and_duplicate_urls(monkeypatch):
    next_link = '<a rel="next" href="?page=2">Next</a>'
    fetch = mock_pages(monkeypatch, "User-agent: *\nAllow: /", DAD + next_link, DAD)
    rows, warnings = cpu.crawl("dadducharger", 2, None)
    assert len(rows) == 1 and not warnings
    assert fetch.call_args.args[1] == CATALOGS["dadducharger"].url + "?page=2"


def test_external_next_link(monkeypatch):
    mock_pages(monkeypatch, "User-agent: *\nAllow: /", DAD + '<a rel="next" href="https://example.org/">Next</a>')
    with pytest.raises(ValueError, match="unexpected next"):
        cpu.crawl("dadducharger", 2, None)


GRID = """
<div class="listing-grid"><div class="product-card-2">
<a class="product-title" href="/product/5600">Ryzen 5 5600</a>
<div class="product-price">Rs. 32,000</div></div></div>
"""


def test_czone_categories(monkeypatch):
    links = '<a href="/processors-intel-pt.86.aspx">Intel</a>'
    mock_pages(monkeypatch, "User-agent: *\nAllow: /", GRID + links, GRID.replace("5600", "5700"))
    rows, warnings = cpu.crawl("czone", 3, None)
    assert len(rows) == 2 and not warnings
    assert parse_page("czone", "<p>No Results Found</p>") == ([], None, [])


def test_junaid_offset(monkeypatch):
    more = '<span>3 Products</span><button class="load-more-btn"></button>'
    fetch = mock_pages(monkeypatch, "User-agent: *\nAllow: /",
                       GRID + GRID.replace("5600", "5700") + more, GRID.replace("5600", "5800"))
    rows, warnings = cpu.crawl("junaidtech", 3, None)
    assert len(rows) == 3 and not warnings
    assert fetch.call_args.args[1].endswith("?page=3")


def test_gpu_czone_uses_offsets_without_changing_cpu(monkeypatch):
    from scrapers.gpu import GPU_CATALOGS
    fetch = mock_pages(monkeypatch, "User-agent: *\nAllow: /",
                       GRID + "<span>2 Products</span>", GRID.replace("5600", "5800") + "<span>2 Products</span>")
    rows, warnings = cpu.crawl("czone", 3, None, GPU_CATALOGS)
    assert len(rows) == 2 and not warnings
    assert fetch.call_args.args[1].endswith("?page=2")
    assert not CATALOGS["czone"].offset_pages
