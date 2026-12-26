"""Extract CPU catalog listings from public retailer HTML."""

from dataclasses import dataclass
import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class Catalog:
    """Pair a store URL with card selectors and its pagination strategy."""
    url: str
    card: str
    title: str
    price: str
    offset_pages: bool = False


CATALOGS = {
    "czone": Catalog(
        "https://www.czone.com.pk/processors-pakistan-ppt.85.aspx",
        ".listing-grid .product-card-2", "a.product-title", ".product-price",
    ),
    "techmatched": Catalog(
        "https://techmatched.pk/product-category/processors/",
        ".catalog__grid article.tm-product-card", ".tm-product-card__title a",
        ".tm-price__now",
    ),
    "buyerspk": Catalog(
        "https://www.buyerspk.com/collections/intel-and-amd-processor-cpu-price-in-pakistan",
        "section.product-card", ".product-card_title a",
        ".price",
    ),
    "parastech": Catalog(
        "https://parastech.pk/pc-components/cpu/",
        "main li.product", ".woocommerce-loop-product__title",
        ".price ins .amount, .price .amount:not(del *)",
    ),
    "junaidtech": Catalog(
        "https://www.junaidtech.pk/processors-cpu",
        ".listing-grid .product-card-2", "a.product-title",
        ".product-price",
    ),
    "dadducharger": Catalog(
        "https://www.dadducharger.com/collections/processors",
        ".pcard-body", "h3 a",
        ".pcard-foot .price",
    ),
    "pakbyte": Catalog(
        "https://www.pakbyte.pk/collections/processors",
        ".product-list--collection .product-item", ".product-item__title",
        ".price:not(.price--compare)",
    ),
}


def clean(tag):
    """Collapse nested HTML text into a single space-separated string."""
    return " ".join(tag.stripped_strings).strip()


def daddu_stock(page):
    """Read the Next.js stream as data only. Chunks may split an object."""
    chunks = []
    for script in page.find_all("script"):
        text = script.get_text().strip().rstrip(";")
        if text.startswith("self.__next_f.push(") and text.endswith(")"):
            try:
                chunk = json.loads(text[text.index("(") + 1:-1])
            except ValueError:
                continue
            if isinstance(chunk, list) and len(chunk) == 2 and chunk[0] == 1 and isinstance(chunk[1], str):
                chunks.append(chunk[1])
    stream = "".join(chunks)
    stock = {}
    for match in re.finditer(r'\{"variantId":', stream):
        try:
            item, _ = json.JSONDecoder().raw_decode(stream, match.start())
        except ValueError:
            continue
        if isinstance(item.get("available"), bool):
            stock.setdefault(item.get("handle"), set()).add(item["available"])
    return stock


def availability(card, url, stock):
    """Classify stock evidence separately from the presence of a cart button."""
    states = stock.get(urlsplit(url).path.rsplit("/", 1)[-1])
    if states is not None:
        if len(states) != 1:
            return "unknown"
        return "in_stock" if True in states else "out_of_stock"
    badges = " ".join(clean(x) for x in card.select(".tm-badge, .inventory, button")).lower()
    classes = card.get("class", [])
    if "outofstock" in classes or re.search(r"sold out|out of stock|unavailable", badges):
        return "out_of_stock"
    if "instock" in classes or "in stock" in badges:
        return "in_stock"
    for button in card.select('button:not([disabled]):not([aria-disabled="true"])'):
        if clean(button).lower() == "add to cart":
            return "cart_enabled"
    return "unknown"


def parse_card(card, spec, stock):
    """Extract a single listing, rejecting ambiguous prices or invalid product links."""
    title = card.select_one(spec.title)
    price = card.select_one(spec.price)
    if not title or not clean(title) or not price:
        raise ValueError("missing title or price")
    link = title if title.name == "a" else title.find_parent("a")
    if not link or not link.get("href"):
        raise ValueError("missing product link")
    url = urljoin(spec.url, link["href"])
    if urlsplit(url).netloc != urlsplit(spec.url).netloc or not url.startswith("https://"):
        raise ValueError("unexpected product domain")
    for old in price.select("s, del, .visually-hidden, .sr-only, .screen-reader-text"):
        old.decompose()
    amount = re.fullmatch(r"(?:Rs\.?|PKR|₨)\s*([0-9]+(?:,[0-9]{3})*)(?:\.00)?", clean(price), re.I)
    if not amount or not (pkr := int(amount[1].replace(",", ""))):
        raise ValueError(f"unrecognized price {clean(price)[:60]!r}")
    name = clean(title)
    return {
        "raw_product_name": name,
        "product_url": url,
        "price_pkr": pkr,
        "build_only": bool(re.search(r"\b(?:builds? only|with (?:full |complete )?(?:pc )?build only)\b", name, re.I)),
        "availability": availability(card, url, stock),
        "condition": "used" if re.search(r"\b(used|pre[- ]owned)\b", name, re.I) else "unknown",
    }


def parse_page(store, html, catalogs=CATALOGS):
    """Return parsed cards, the continuation link or count, and extraction warnings."""
    spec = catalogs[store]
    page = BeautifulSoup(html, "html.parser")
    cards = page.select(spec.card)
    if not cards:
        if store == "czone" and "No Results Found" in page.stripped_strings:
            return [], None, []
        raise ValueError("no product cards found, check page layout or access")
    stock = daddu_stock(page) if store == "dadducharger" else {}
    rows, warnings = [], []
    for index, card in enumerate(cards, 1):
        try:
            rows.append(parse_card(card, spec, stock))
        except ValueError as exc:
            warnings.append(f"card {index}: {exc}")
    if (store == "junaidtech" and page.select_one(".load-more-btn")) or spec.offset_pages:
        total = next((int(m[1]) for text in page.stripped_strings
                      if (m := re.fullmatch(r"(\d+) Products", text))), None)
        if total:
            return rows, total, warnings
        warnings.append("Load More count missing, only visible cards collected")
    link = page.select_one('a[rel~="next"][href], a.next[href]')
    return rows, link.get("href") if link else None, warnings
