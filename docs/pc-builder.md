# PC builder

Open **PC builder** beside the five component searches. The controls recalculate
automatically. The initial Rs. 300,000 budget and Rs. 50,000 allowance are
editable examples. Set the allowance to your actual estimate for the PSU, case, cooler, fees and any other unpriced items. Use zero for a parts-only
budget. The builder does not fetch prices for those items.

Run the component pipelines described in the README before opening the builder.
It reads the local audit and coverage files through the existing advisers.
Programming and office builds do not require the GPU catalog.

## Selection rules

The planner selects one CPU, one motherboard, one desktop RAM listing and one internal SSD.
Gaming, editing and rendering also include one graphics card. It uses advertised
prices in PKR. The component ML estimates do not count toward spending.

| Use | Weights for CPU / GPU / RAM / SSD | Minimum RAM | Minimum SSD | Minimum VRAM |
| --- | --- | ---: | ---: | ---: |
| Gaming | 30 / 52 / 10 / 8 | 16 GB | 480 GB | 6 GB |
| Video editing | 31 / 26 / 23 / 20 | 16 GB | 500 GB | 6 GB |
| 3D rendering | 20 / 57 / 16 / 7 | 16 GB | 480 GB | 8 GB |
| Programming | 50 / 0 / 32 / 18 | 16 GB | 480 GB | Integrated |
| Office and study | 40 / 0 / 35 / 25 | 8 GB | 240 GB | Integrated |

These are adjustable-in-code preferences in recommendation/build.py. Each score
is a weighted sum of base-two logarithms. CPU and GPU Blender scores need at
least three runs. Graphics utility combines 70% rendering score and 30% VRAM
on the logarithmic scale. RAM and storage stop earning points at profile targets.
Office CPU utility stops at 150 Blender points. This favors cheaper options on
ties. Blender results are proxies and do not establish gaming FPS, compilation
speed or video editing performance. SSD speed, memory latency and power consumption do not enter the objective.
The board price counts toward the budget. The board itself earns no performance points.

The algorithm keeps the cheapest eligible listing per model, discards dominated
GPU and SSD pairs, then considers every allowed CPU and RAM pairing with the
lowest-priced eligible board and best affordable remaining pair. Choose a
specific motherboard to constrain the search to that model. Replacing its
offer keeps the selected model. Switch back to Automatic to allow other boards. It minimizes cost for equal utility. If no
combination fits, the displayed minimum includes the current allowance.

Sold-out offers, exclusions, conflicting model links, flagged price discrepancies
and hidden URLs are skipped. The used toggle filters known used listings only.
Check stock and condition with the retailer. Replace hides a URL for this
builder session and can change the entire combination. Restore component-search
exclusions in the corresponding component tab.

## Platform limits

Only one- or two-module desktop kits with a known DDR generation qualify.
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
