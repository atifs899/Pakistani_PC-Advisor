"""Collect drive listings using the shared retailer HTML adapters."""
from dataclasses import replace
from urllib.parse import urljoin

from scrapers.cpu import main
from scrapers.stores.cpu import CATALOGS

PATHS = {
    "czone": "/solid-state-drives-ssd-pakistan-ppt.263.aspx",
    "junaidtech": "/solid-state-drives-ssd",
    "techmatched": "/product-category/storage-in-pakistan/",
    "parastech": "/pc-components/storage-devices/",
    "pakbyte": "/collections/internal-ssd",
    "buyerspk": "/collections/ssd",
}
SSD_CATALOGS = {store: replace(CATALOGS[store], url=urljoin(CATALOGS[store].url, path),
                               offset_pages=store == "czone")
                for store, path in PATHS.items()}


if __name__ == "__main__":
    raise SystemExit(main("ssd", SSD_CATALOGS))
