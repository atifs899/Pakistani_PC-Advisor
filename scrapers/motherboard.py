"""Desktop motherboard catalogs using the existing retailer adapters."""
from dataclasses import replace
from urllib.parse import urljoin

from scrapers.cpu import main
from scrapers.stores.cpu import CATALOGS

PATHS = {
    "czone": "/motherboards-pakistan-ppt.157.aspx",
    "junaidtech": "/motherboards",
    "techmatched": "/product-category/motherboards/",
    "parastech": "/pc-components/motherboard/",
    "pakbyte": "/collections/motherboards",
}
BOARD_CATALOGS = {store: replace(CATALOGS[store], url=urljoin(CATALOGS[store].url, path),
                                 offset_pages=store == "czone")
                  for store, path in PATHS.items()}


if __name__ == "__main__":
    raise SystemExit(main("motherboard", BOARD_CATALOGS))
