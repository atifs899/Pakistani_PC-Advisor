# CPU retailer inspection, 16 December 2026

The refresh collected 328 distinct listing URLs across seven stores. AMD House
was retired because it offers build-only prices. Its archived files are ignored.

| Store | Pages | Listings | Where the data came from |
| --- | ---: | ---: | --- |
| [ParasTech](https://parastech.pk/pc-components/cpu/) | 1 | 17 | WooCommerce product list. Read the title's parent link, ignore deleted prices and use the card stock class. The CPU category can miss miscategorized products. |
| [Daddu Charger](https://www.dadducharger.com/collections/processors) | 2 | 28 | Read each .pcard-body including streamed fragments, discard the struck price, then match the URL handle to variant availability in the embedded Next.js JSON chunks. No private API calls. |
| [PakByte](https://www.pakbyte.pk/collections/processors) | 4 | 96 | Shopify collection grid. Use product-item title, current price and inventory text. |
| [BuyersPK](https://www.buyerspk.com/collections/intel-and-amd-processor-cpu-price-in-pakistan) | 1 | 8 | Shopify product cards contain repeated link and price elements for different layouts. Read one per card. |
| [JunaidTech](https://www.junaidtech.pk/processors-cpu) | 7 | 100 | The public page parameter is a one-based position. Read batches starting at 1, 16, 31 and so on until the displayed count is reached. |
| [TechMatched](https://techmatched.pk/product-category/processors/) | 5 | 49 | Read tm-product-card titles, tm-price__now without hidden labels, and stock badges. |
| [Czone](https://www.czone.com.pk/processors-pakistan-ppt.85.aspx) | 11 | 30 | Follow the ten processor family links, deduplicate grid cards by URL. The i3 page explicitly reported no results. |

## Other stores reviewed

- [RB Tech terms](https://rbtechngames.com/terms-and-conditions/) restrict downloads. Its crawler rules were reachable on refresh.
- [ZAH Computers](https://zahcomputers.pk/page/terms-and-conditions/) requires written consent for automated pricing or inventory collection. No adapter was enabled.

## How to interpret a snapshot

- The scraper checks robots.txt, waits at least two seconds per catalog request and follows only expected numbered links on the same site. Robots directives do not grant reuse rights. Review site terms before scheduled collection or publication.
- Prices are the displayed amounts in PKR before checkout charges. A listing can be sold out. A working cart button alone gets the separate value `cart_enabled`. Missing or conflicting evidence gets `unknown`.
- `build_only=False` means the store has no configured blanket build restriction. Check individual offers before treating them as standalone. Condition defaults to unknown unless the title identifies used stock.
- Deduplication uses exact product URLs within each store snapshot. Keep suffixes, packaging and warranties separate when matching models. Validate prices against detail pages before recommending purchases.
- Run `python -m scrapers.cpu all --pages 20` inside the virtual environment. The cap applies per store.

## Audit findings

Run `python -m preprocessing.audit_cpu`. Of 328 rows, 155 were candidates across
62 models, 146 needed review and 27 were excluded. Only 34 models had candidates
from multiple stores. The 100 parsed model labels include a workstation model.
Condition was unknown on 327 rows and packaging on 119. Candidates still require
condition checks before new-only training. No external benchmark files were present.

The audit excludes complete systems, workstation parts, known used, build-only
and sold-out offers. It holds unconfirmed stock, duplicate titles or URLs,
invalid prices and inconsistent model names for review. The three conflicting
URLs were checked against detail headings. TechMatched's Ryzen 9 7900X and
Ultra 7 265K and PakByte's 7950X headings agreed with the catalog titles.

Price screening uses one median per store per model across packaging types.
With three or more stores it flags prices over 25% away from the median of
store medians. With two it flags both sides of a gap exceeding 25% of the
lower median. These thresholds are review heuristics. Packaging differences
can explain some gaps. Summary ranges include review prices and unconfirmed
stock. The in_stock_stores column counts only candidate stores.
