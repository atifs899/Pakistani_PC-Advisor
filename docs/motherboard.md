# Motherboard search and build planning

## Refresh local data

Run these commands from the repository root after installing the project dependencies.
Check each collection completed before preprocessing. The audit reads the newest
available snapshot per store, which may predate a failed refresh.

```powershell
.\.venv\Scripts\python.exe -m scrapers.motherboard all --pages 30
.\.venv\Scripts\python.exe -m preprocessing.motherboard
.\.venv\Scripts\python.exe -m ml.train motherboard
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

The audit, coverage and training tables in data/processed and fitted artifacts
in models stay local. PC Builder requires the motherboard audit and coverage.

## Data and validation

| Retailer | Collected | Eligible offers |
| --- | ---: | ---: |
| Czone | 51 | 49 |
| JunaidTech | 308 | 291 |
| PakByte | 366 | 267 |
| ParasTech | 41 | 26 |
| TechMatched | 173 | 173 |
| Total | 939 | 806 |

The audit identified 512 variants. The 441 training targets are medians of
retailer medians, excluding known used boards, sold-out offers, build-only
listings and detected URL conflicts. The other 71 variants have no model
estimate. Retail titles can omit revision numbers, memory type or wireless
features. Check the complete original title and manufacturer's specifications.

Log-target Ridge won on chipset holdout MAE. Inputs include brand, series,
socket, DDR generation, chipset, generation digit, chipset prefix and name
markers for compact models, wireless support and E suffixes. These markers
are price signals only. No dimensions or radio capabilities are guaranteed.

| Cross-validation | Mean absolute error | Mean absolute percentage error |
| --- | ---: | ---: |
| One model held out | Rs. 10,851 | 14.31% |
| One chipset held out | Rs. 13,373 | 20.61% |
| Chipset holdout median baseline | Rs. 32,378 | 54.67% |

Chipset validation keeps every variant of each of 25 chipsets together.
The same folds informed model selection. Future prices may differ.

## Search and compatibility

Search by brand, socket, chipset, memory generation or product series.
Compare up to three store offers. The same-chipset tab matches DDR type,
and the lowest platform prices tab searches across chipsets for the same
socket and DDR type under the budget or default price cap.

PC Builder uses a listed price for the board. Automatic chooses the cheapest
eligible offer for each CPU and RAM pairing. Pinning a model restricts the
search to that board. The 41 boards with unknown memory type are excluded
from the builder, as are flagged URL conflicts. Used boards can be disabled.

Platform rules follow [AMD AM4](https://www.amd.com/en/products/processors/chipsets/am4.html),
[AMD AM5](https://www.amd.com/en/products/processors/chipsets/am5.html),
[Intel LGA1200](https://www.intel.com/content/www/us/en/support/articles/000056574/processors.html),
[Intel LGA1700](https://www.intel.com/content/www/us/en/support/articles/000092149/processors.html)
and [Intel LGA1851](https://www.intel.com/content/www/us/en/support/articles/000099723/processors.html).
The builder conservatively skips AM4 300-series boards and limits Ryzen
1000/2000 selections to B450/X470. It excludes Intel 11th generation on H410
and B460. This is a platform screen. Verify the exact CPU support list, board
revision, BIOS, memory kit, storage ports, GPU slots, power delivery, case size
and display output for integrated graphics before purchasing.
