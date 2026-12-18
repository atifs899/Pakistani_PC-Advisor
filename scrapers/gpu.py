"""Collect desktop graphics cards from the same retailer storefronts."""
from dataclasses import replace
from urllib.parse import urljoin

from scrapers.cpu import main
from scrapers.stores.cpu import CATALOGS

PATHS = {
    "techmatched": "/product-category/graphics-card-in-pakistan/",
    "buyerspk": "/collections/graphic-card-pakistan",
    "czone": "/graphic-cards-pakistan-ppt.154.aspx",
    "junaidtech": "/graphics-cards-gpu",
    "parastech": "/pc-components/graphic-card/",
    "dadducharger": "/collections/new-graphics-card",
    "pakbyte": "/collections/graphic-cards",
}
GPU_CATALOGS = {store: replace(CATALOGS[store], url=urljoin(CATALOGS[store].url, path),
                               offset_pages=store == "czone")
                for store, path in PATHS.items()}


if __name__ == "__main__":
    raise SystemExit(main("gpu", GPU_CATALOGS))
