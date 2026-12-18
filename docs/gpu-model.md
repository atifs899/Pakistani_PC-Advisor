# GPU price estimates and recommendations

## Reproduce the December 18, 2026 workflow

Use the project virtual environment and the local Blender Open Data ZIP from
[CPU preparation](cpu-training.md). The GPU steps leave the CPU artifact intact.

```powershell
.\.venv\Scripts\python.exe -m scrapers.gpu all --pages 35
.\.venv\Scripts\python.exe -m preprocessing.gpu_scores
.\.venv\Scripts\python.exe -m preprocessing.gpu
.\.venv\Scripts\python.exe -m ml.train gpu
.\.venv\Scripts\python.exe -m ml.predict gpu "RTX 3060 12GB"
```

Check scraper warnings before training. The audit uses the latest file per
store, so verify dates if a refresh fails. In Streamlit select GPU and enter
a model including its VRAM. The Python interface is
`GpuAdvisor.load().recommend("RTX 5060 Ti 16GB", budget=250000)` from
`recommendation.engine`.

## Coverage and matching

The seven GPU catalogs yielded 669 fixed-price listings. PakByte contributed
316, JunaidTech 146, TechMatched 111, Czone 45, ParasTech 19, Daddu Charger 19
and BuyersPK 13. Two variable starting prices were skipped. Of the captured
listings, 96 lacked a supported unambiguous chip and capacity and 119 were sold
out, with 27 overlapping. This left 481 eligible offers, including listings
whose stock requires verification. Of 72 named variants, 52 had offers and 45
had training targets and sufficient benchmark data.

Suffixes and VRAM are part of the key. Board partner, cooler, clock and warranty
differences remain in listing titles. The training target is the median across
store medians, excluding known used offers and conflicting links. Unknown
condition and unverified stock remain. Twenty-two targets use one retailer.

The local December 16 [Blender Open Data](https://opendata.blender.org/download/)
archive yielded 15,673 complete 4.5.0 runs across 96 chips. Use the median total
samples per minute over Monster, Junkshop and Classroom with at least three
single-device runs. The selected backends are OptiX for RTX, CUDA for GTX,
HIP for RX and oneAPI for Arc. The training set covers RTX, GTX and RX.
VRAM variants share a chip score. Blender measures rendering throughput.
For gaming, check independent benchmarks. Check the power supply, connectors
and physical fit before purchase.

## Model selection

Each of 27 folds holds out all suffix and memory variants sharing a series
and base number. Each of 45 models contributes once. Predictors are Blender
score, capacity, series and the thousands digit of the chip number as a
generation proxy. Simple regression uses only score. Log regressors fit the
natural log of price and exponentiate predictions before evaluation.

| Method | Family MAE in PKR | Family MAPE | R² |
| --- | ---: | ---: | ---: |
| Median baseline | 147,171 | 70.71% | −0.069 |
| Simple linear | 166,083 | 102.13% | 0.298 |
| Multiple linear | 157,307 | 91.64% | 0.327 |
| Ridge | 152,770 | 94.69% | 0.342 |
| Multiple linear on log prices | 45,885 | 16.80% | 0.856 |
| Ridge on log prices | 47,258 | 17.06% | 0.847 |

The log-price multiple regression won by family MAE. Median absolute error
was PKR 19,006. 31 of 45 estimates were within 20%. The RTX 5090 32GB alone
missed by PKR 910,353, so the average is sensitive to high-end cards.
Scores reflect model selection on one snapshot. They cannot establish future
accuracy. The fitted model, JSON metadata, validation CSV and datasets remain
local under models and data, outside Git.
