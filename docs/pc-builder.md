# PC builder

Open **PC builder** beside the five component searches. The controls recalculate
automatically. A blank reserve sets aside one sixth of the budget rounded down,
capped at Rs. 50,000. If necessary, Auto reduces that allowance to leave room
for the cheapest eligible combination. For example, at Rs. 75,000 with a
Rs. 65,489 parts minimum, Auto leaves Rs. 9,511 for extras. Enter a fixed
reserve to protect your own estimate, or zero for parts only. The builder
does not price the PSU, case, cooling or fees. Check these separately.

Run the component pipelines described in the README before opening the builder.
It reads the local audit and coverage files through the existing advisers.
Programming and office builds do not require the GPU catalog.

## Selection rules

The planner selects one CPU, one motherboard, one desktop RAM listing and one internal SSD.
Gaming, editing and rendering also include one graphics card. It uses advertised
prices in PKR. The component ML estimates do not count toward spending.

| Use | Weights for CPU / GPU / RAM / SSD | Minimum RAM | Minimum SSD | Minimum VRAM |
| --- | --- | ---: | ---: | ---: |
| Gaming | 30 / 52 / 10 / 8 | 8 GB | 256 GB | 4 GB |
| Video editing | 31 / 26 / 23 / 20 | 16 GB | 500 GB | 6 GB |
| 3D rendering | 20 / 57 / 16 / 7 | 16 GB | 480 GB | 8 GB |
| Programming | 50 / 0 / 32 / 18 | 8 GB | 256 GB | Integrated |
| Office and study | 40 / 0 / 35 / 25 | 8 GB | 240 GB | Integrated |

Gaming and Programming use SSDs from 256 GB up to 511 GB only when no eligible
build with at least 512 GB fits after the reserve. Once a 512 GB or larger drive
fits, both rankings select within that tier before considering other upgrades.
The minimum budget still reflects the cheapest eligible build.

These thresholds determine eligibility. Higher capacities can still earn more
points when the budget allows. Check the requirements of your games and tools.
These are adjustable-in-code preferences in recommendation/build.py. Each score
is a weighted sum of base-two logarithms. CPU and GPU Blender scores need at
least three runs. Graphics utility combines 70% rendering score and 30% VRAM
on the logarithmic scale. RAM and storage stop earning points at profile targets.
Office CPU utility stops at 150 Blender points. This favors cheaper options on
ties. Blender results are proxies and do not establish gaming FPS, compilation
speed or video editing performance. SSD speed, memory latency and power consumption do not enter the objective.
The board price counts toward the budget. The board itself earns no performance points.

The algorithm keeps the cheapest eligible listing per model, discards dominated
GPU and SSD pairs, then considers every allowed CPU and RAM pairing. The
performance pass uses the lowest-priced eligible board and best affordable
remaining pair. Choose a
specific motherboard to constrain the search to that model. Replacing its
offer keeps the selected model. Switch back to Automatic to allow other boards. It minimizes cost for equal utility. If no
combination fits, the displayed minimum includes the current allowance.

## ML-assisted ranking

The switch defaults to on. The first pass still finds the original performance
build. The second maximizes workload score plus price bonuses, with the first
build's actual parts subtotal as its spending ceiling. The reserve stays fixed.
The second pass rebuilds the graphics and storage frontier with the new scores.
For each platform it also keeps compatible boards whose bonus improves on all
cheaper boards. A pinned board remains mandatory. Disabling assistance keeps
price comparisons visible and uses the original ranking.

Each model's cheapest eligible offer receives an estimate through the same
catalog lookup used for component search. RAM uses the offer brand when
supported. SSD tries series, brand and general models in order. CPU, GPU and
motherboard use their respective regressions. Predictions are cached with the
loaded adviser, which Streamlit refreshes when the source files change.

For a positive estimate E and listed price P, the price bonus is

```text
gap = max(0, 1 - P/E)
scale = max(0.10, family_MAPE_percent / 100)
bonus = min(1, gap / scale)
assisted score = workload score + sum of part bonuses
```

For example, a Rs. 90,000 listing against a Rs. 100,000 estimate with 20%
family MAPE earns 0.5 points. The default scale is 25% when the fitted model
lacks the percentage metric, as in the original CPU bundle. Known used parts,
missing estimates and offers priced at or above their estimates earn zero.
Unknown condition can include used parts. Family MAPE describes aggregate
validation error, not the reliability of an individual prediction.

The one-point cap, 10% floor and default scale are hand-set safeguards. The
original workload score can fall by at most five points for a dedicated build
and four for an integrated build. The UI reports the change in workload points
and actual subtotal relative to the first pass. A gap against an estimate is
not a guaranteed saving. Some of these offers contributed to model training.

### Historical snapshot comparison before lowering Gaming and Programming minimums

With the saved December 2026 data, default used-part setting, automatic board,
no hidden offers and a Rs. 50,000 reserve, we checked all five profiles at
Rs. 150k, 200k, 250k, 300k, 350k, 400k, 500k, 700k and 1,000k.
Of 45 requests, 22 changed selections. Nineteen kept both cost and workload
score unchanged. Three lowered cost and workload score. The largest workload
decrease was 1.53 points. No request exceeded its original subtotal. The
Rs. 300,000 gaming example changed RAM at the same Rs. 243,978 parts subtotal.
This checks behavior on a fixed catalog. It does not measure satisfaction,
gaming performance or future purchase savings.

Sold-out offers, exclusions, conflicting model links, flagged price discrepancies
and hidden URLs are skipped. The used toggle filters known used listings only.
Check stock and condition with the retailer. Replace hides a URL for this
builder session and can change the entire combination. Restore component-search
exclusions in the corresponding component tab.

## Platform limits

Desktop DIMMs must have a known DDR generation. The builder excludes known
kits above two sticks. When the count is missing, it uses the advertised total
capacity and asks you to verify the number of sticks and slots.
The planner uses DDR4 on AM4 and LGA1200, DDR5 on AM5 and LGA1851, and either
generation on LGA1700 depending on the board. Verify the exact CPU support list,
BIOS, DIMM slots, supported speeds and profiles before purchase. The storage
options require either a 2.5-inch SATA connection or an M.2 2280 NVMe slot.
Verify inferred drive formats. Dedicated graphics require separate clearance,
PSU and connector checks. Exact BIOS, connectors, PSU, cooler and chassis compatibility remain unverified.

Reference specifications include [AMD AM4](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-5-5600.html),
[AMD AM5](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-5-7600.html),
[Intel LGA1200](https://www.intel.com/content/www/us/en/products/sku/199278/intel-core-i510400f-processor-12m-cache-up-to-4-30-ghz/specifications.html),
[Intel LGA1700](https://www.intel.com/content/www/us/en/support/articles/000092149/processors.html)
and [Intel LGA1851](https://www.intel.com/content/www/us/en/products/sku/241067/intel-core-ultra-5-processor-245k-24m-cache-up-to-5-20-ghz/specifications.html).

Integrated graphics builds use a conservative list of verified CPUs and require
a motherboard with a display output. The supported chips are the
[Ryzen 5 5600G](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-5-5600g.html),
[Ryzen 7 5700G](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-7-5700g.html),
[Ryzen 5 7600](https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-5-7600.html),
[Core i3-12100](https://www.intel.com/content/www/us/en/products/sku/134584/intel-core-i312100-processor-12m-cache-up-to-4-30-ghz/specifications.html)
and [Core i5-12400](https://www.intel.com/content/www/us/en/products/sku/134586/intel-core-i512400-processor-18m-cache-up-to-4-40-ghz/specifications.html).
