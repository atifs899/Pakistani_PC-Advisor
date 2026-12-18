"""Collect memory modules using existing retailer adapters."""
from dataclasses import replace
from urllib.parse import urljoin

from scrapers.cpu import main
from scrapers.stores.cpu import CATALOGS

PATHS = {
    "techmatched": "/product-category/rams/",
    "czone": "/memory-module-ram-pakistan-ppt.127.aspx",
    "junaidtech": "/ram-memory",
    "parastech": "/pc-components/ram/",
    "pakbyte": "/collections/memory-sticks",
}
RAM_CATALOGS = {store: replace(CATALOGS[store], url=urljoin(CATALOGS[store].url, path),
                               offset_pages=store == "czone")
                for store, path in PATHS.items()}


if __name__ == "__main__":
    raise SystemExit(main("ram", RAM_CATALOGS))
