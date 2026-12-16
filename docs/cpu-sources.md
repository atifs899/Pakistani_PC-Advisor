# CPU retailer inspection, 16 December 2026

The live test read 17 catalog pages across seven stores. It collected 213
listing URLs plus 60 build-only URLs. Several stores can list the same CPU.
The counts below describe one snapshot. They do not measure unique CPU models.

| Store | Pages | Listings | Where the data came from |
| --- | ---: | ---: | --- |
| [ParasTech](https://parastech.pk/pc-components/cpu/) | 1 | 17 | WooCommerce product list. Read the title's parent link, ignore deleted prices and use the card stock class. The CPU category can miss miscategorized products. |
| [Daddu Charger](https://www.dadducharger.com/collections/processors) | 2 | 28 | Read each .pcard-body including streamed fragments, discard the struck price, then match the URL handle to variant availability in the embedded Next.js JSON chunks. No private API calls. |
| [PakByte](https://www.pakbyte.pk/collections/processors) | 4 | 96 | Shopify collection grid. Use product-item title, current price and inventory text. |
| [BuyersPK](https://www.buyerspk.com/collections/intel-and-amd-processor-cpu-price-in-pakistan) | 1 | 8 | Shopify product cards contain repeated link and price elements for different layouts. Read one per card. |
| [JunaidTech](https://www.junaidtech.pk/processors-cpu) | 1 | 15 | Nuxt returns initial listing-grid cards, product-title links and product-price elements. Load More is a button. Only the initial batch is supported. |
| [TechMatched](https://techmatched.pk/product-category/processors/) | 5 | 49 | Read tm-product-card titles, tm-price__now without hidden labels, and stock badges. |
| [AMD House](https://amdhouse.pk/product-category/processors/) | 3 | 60 | WooCommerce cards include current and deleted amounts. The store banner restricts purchases to builds. Exclude these rows from standalone comparison and training. |

## Other stores reviewed

- [Czone](https://www.czone.com.pk/robots.txt) and [RB Tech](https://rbtechngames.com/robots.txt) returned HTTP 403 during robots checks. No automated catalogs were requested. [RB Tech terms](https://rbtechngames.com/terms-and-conditions/) also restrict downloads.
- [ZAH Computers](https://zahcomputers.pk/page/terms-and-conditions/) requires written consent for automated pricing or inventory collection. No adapter was enabled.

## How to interpret a snapshot

- The scraper checks robots.txt, waits at least two seconds per catalog request and follows only expected numbered links on the same site. Robots directives do not grant reuse rights. Review site terms before scheduled collection or publication.
- Prices are the displayed amounts in PKR before checkout charges. A listing can be sold out. A working cart button alone gets the separate value `cart_enabled`. Missing or conflicting evidence gets `unknown`.
- `build_only=False` means the store has no configured blanket build restriction. Check individual offers before treating them as standalone. Condition defaults to unknown unless the title identifies used stock.
- Deduplication uses exact product URLs within each store snapshot. Keep suffixes, packaging and warranties separate when matching models. Validate prices against detail pages before recommending purchases.
- Run `python -m scrapers.cpu all --pages 10` inside the virtual environment to repeat. This cap applies to each store. Failures are reported separately and successful stores keep their output.
