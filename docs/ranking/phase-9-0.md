# Phase 9.0 | Can PC Advisor learn to rank builds?

**Proceed with candidate generation and a small reviewer pilot. Defer training a production ranker.**
The catalog provides plenty of alternatives. The missing evidence is which alternatives people prefer
for a particular task at a particular budget. No independent build ratings were found in the project.
The public sources reviewed below cannot answer that question on their own.

## What the current ML changes

I compared the existing performance rules (A) against those same rules with the price model bonus (B).
Across 910 requests, both returned a build in 806 cases and reported insufficient funds in 104.
In **28 of 806 feasible requests (3.47%)** B changed at least one offer URL. Every changed result
cost less and had a lower score under A's formula. No selected combination exceeded its budget or
failed the checked platform rules. The audit measures decisions, not user satisfaction or accuracy.

| Workload | Minimum parts, Rs. | Feasible per 91 budgets | Changes with used allowed | Changes excluding known used | Distinct A builds with used allowed |
|---|---:|---:|---:|---:|---:|
| Gaming | 87,287 | 83 | 1 | 1 | 49 |
| Programming | 65,489 | 87 | 4 | 4 | 18 |
| Office & study | 65,489 | 87 | 3 | 3 | 5 |
| Video editing | 138,788 | 73 | 0 | 2 | 52 |
| 3D rendering | 139,278 | 73 | 5 | 5 | 47 |

For example, at Rs. 420,000 for gaming with used offers allowed, B switched the processor and board.
Parts fell from Rs. 365,460 to Rs. 346,460. A's score fell by about one point. The Rs. 19,000
difference is a trade-off between different products. Ask reviewers whether they would accept it.
Do not describe it as savings on an identical PC or as a measured loss in gaming speed.

### Scope and counting method

The grid covers Rs. 50,000 through 500,000 in Rs. 5,000 steps, five workload profiles and both
used-part settings. Every run uses automatic reserve, automatic board selection and no hidden URLs.
The reserve starts at one sixth of budget, capped at Rs. 50,000, and can shrink to fit the cheapest
parts. The floors above exclude the case, power supply, cooling and fees. A feasible result may leave
too little for those items. Never market it as a guaranteed complete working PC.

Each model contributes its cheapest eligible saved offer. The audit counts CPU, board and RAM
triples by cost, matching sockets, chipset restrictions and memory generation. It counts affordable
SSD and optional GPU combinations by binary search on their sorted prices, preserving ties. It applies
the builder's minimum specifications and 512 GB preference for gaming and programming when feasible.
This counts model combinations before score-based pruning. Similar boards can create many near-duplicates.
Vendor CPU lists, BIOS, power, thermals, physical fit and individual storage connectors need separate checks.

| Used allowed, Rs. 200,000 | Combinations after storage preference | At or below A's subtotal |
|---|---:|---:|
| Gaming | 518,352 | 511,357 |
| Programming | 81,812 | 72,036 |
| Office & study | 166,458 | 10,117 |
| Video editing | 49,876 | 48,740 |
| 3D rendering | 35,348 | 34,533 |

Of the 806 feasible requests, 760 have at least five combinations after storage preference and
746 still have five under A's subtotal. In 42 requests only one choice survives the preference.
Return the available choices in sparse cases and exclude singletons from ranking metrics.
The grid contains only 168 distinct A model lists across both settings and all workloads.
Nearby budgets often repeat the same build. The 910 rows are test cases, not independent buyers.

## Data quality

The processed snapshot in commit `303cf90` contains 2,660 listings observed December 16–19, 2026.
The coverage files include models the builder screens out. Counts below use the default gaming
profile before cross-component pairing, with known used products allowed.

| Category | Listings | Coverage rows | Eligible models | With estimate | Explicitly in stock |
|---|---:|---:|---:|---:|---:|
| CPU | 328 | 100 | 84 | 84 | 39 |
| GPU | 669 | 72 | 46 | 45 | 39 |
| RAM | 333 | 149 | 54 | 54 | 36 |
| SSD | 391 | 148 | 77 | 77 | 27 |
| Motherboard | 939 | 512 | 415 | 408 | 216 |

* Condition is unknown in 2,593 listings. The remaining 67 say used. Excluding known used offers
  cannot guarantee new stock. Show uncertainty to reviewers and keep it as a feature.
* Explicit stock differs from a working cart button. Record both, plus store, date and URL for audit.
  Keep URLs and product identifiers out of model inputs to reduce memorization.
* The coverage tables lack Blender scores for 2 CPUs and 9 GPUs. The builder requires at least three
  benchmark runs. Office and programming each rely on a hard-coded list of five integrated-graphics CPUs.
  Broader CPU coverage would improve variety in these two groups.
* Missing or unknown fields include RAM form factor (53 of 149), module count (45), latency (54),
  board DDR generation (41 of 512), and SSD generation (63 of 148). Preserve missingness. Never infer
  compatibility from a missing DDR field. Log estimate source and missing estimates separately.
* RAM offers are grouped by normalized model before the brand-specific estimate. Record the actual
  brand and offer ID in the pilot. A brand comparison needs additional offers beyond the cheapest one.

## External data review

| Source | Suitable use | Decision |
|---|---|---|
| [Blender Open Data](https://opendata.blender.org/about/) | Public CPU/GPU Cycles rendering results, downloadable CSV or JSON | Keep version, device and run count. Use for rendering. These scores cannot establish gaming FPS. |
| [Tom's Hardware GPU hierarchy](https://www.tomshardware.com/reviews/gpu-hierarchy,4388.html) | Gaming comparisons by resolution and settings | Reference check only. Match the same benchmark suite and exact card before comparing. |
| [PC game FPS dataset](https://github.com/emilioagustin83/pc-game-fps-dataset) | CC BY 4.0 estimates for reference GPUs | Do not use as measured outcomes or preference labels. These are outputs of another model. |
| [PugetBench](https://benchmarks.pugetsystems.com/benchmarks/index.php/) | Application-specific results for editing systems | Check hardware, application and benchmark versions. Results can depend on the complete system. |
| [OpenBenchmarking](https://openbenchmarking.org/) | Timed compilation tests | Optional evidence for programming. Compare identical test profiles, compiler settings and units. |
| [PCPartPicker Pakistan](https://www.partpickerpakistan.com/) | Local price and community build examples | Useful for realistic scenarios. Public examples and engagement counts do not show which alternatives a buyer considered. |
| [PC part dataset](https://github.com/docyx/pc-part-dataset) and [TechFuelHQ](https://github.com/iBlessi/pc-builder-parts) | Supplemental specifications and compatibility research | Match exact models and verify provenance. TechFuelHQ states CC BY 4.0. Keep local retailer prices. |

No external dataset was imported. The review checked source descriptions and relevance, not
record-level overlap. Before bulk reuse, check data rights separately from code licenses, record
attribution, freeze a version, and report how many eligible models match unambiguously.
For office work, start with buyer ratings of affordability and practical needs. No common
benchmark here directly measures the value of a study PC.

## Pilot design and independent evaluation

1. **Phase 9.1.** Preserve A and B unchanged. Build a separate bounded generator. At Rs. 500,000
   gaming already has 329,282,538 combinations with used offers allowed. Avoid enumerating them.
   Sample across spending bands, platforms, GPU tiers, RAM and storage, with a fixed seed.
   The existing optimizer discards board and GPU/SSD options using its own score. That shortcut
   could discard a new model's winner. Always retain the existing winners as controls.
2. **Pilot.** Use [20 scenario briefs](pilot.csv), four per workload, deliberately including
   some known disagreements. These are development examples. Keep them out of the final test.
   Start with up to 200 diverse candidates per scenario and select five meaningful alternatives.
   Keep the A and B winners once each. Avoid alternatives differing only by retailer or an
   inconsequential board variation. If five distinct choices do not exist, record fewer.
3. **Collect ratings.** Recruit three independent reviewers per scenario with relevant experience.
   Show the task, parts, store prices, condition, stock evidence and reserve. Hide algorithm names,
   predicted values and ranking order. Randomize order independently. Ask for 0–4 suitability,
   a preferred build or tie, and a short reason. Allow reviewers to flag a compatibility issue or
   abstain. Store a pseudonymous reviewer ID, scenario ID, snapshot ID, build ID and rating.
   Up to 300 judgments cover 100 build presentations in 20 groups. They do not make 300 independent
   training scenarios. Measure agreement on pairs and how often all alternatives tie.
4. **Decision after pilot.** Revise unclear briefs if reviewers disagree about the intended task.
   As provisional gates, require at least 16 groups with two distinct median ratings and at least
   70% agreement between reviewers on pairs both rated without ties. Report ties and abstentions
   separately. If the gates fail, improve the options or rubric before spending more reviewer time.
5. **Training study.** Aim initially for 200 additional scenario groups, subject to pilot results.
   Use the median rating for each option. Compare a simple linear scoring model with
   [LightGBM LambdaRank](https://lightgbm.readthedocs.io/en/stable/pythonapi/lightgbm.LGBMRanker.html).
   Keep each scenario's rows together. Features can include workload, actual spend, budget left,
   capacities and benchmarks. Run the same experiment with and without predicted prices and gaps.
   Fit upstream price features out of fold or freeze earlier snapshots. Never train against A's scores.
6. **Fair test.** Reserve disjoint groups for testing before tuning. Group near-duplicate briefs,
   repeated candidate sets and both used settings together. Audit overlap across splits. Use
   [grouped cross-validation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html)
   on development data. A 15% test of 200 scenarios has only 30 groups, so per-workload results
   will be exploratory. Add a future snapshot test when available.
7. **Report two comparisons.** On shared rated lists under A's subtotal, score A by utility, B
   by utility plus bonus and C by learned score. Use the same tie rule for each. Report mean
   NDCG@3 with gains 0, 1, 3, 7, 15, top-choice agreement accepting any highest-rated option,
   and accuracy on unequal pairs. Exclude all-zero groups from NDCG and report their count.
   Separately ask blinded reviewers to compare the actual end-to-end winners, including options
   outside the rated shortlist. Report wins, ties and losses, spending differences, violations,
   fallback frequency and paired uncertainty intervals by scenario group.
8. **Release gate.** Require zero supported rule violations and no increase over A's parts subtotal.
   Keep C experimental unless independent tests show a reliable benefit over both existing modes.
   If reviewers are unavailable, use synthetic labels only for software checks and retain B in production.

## Deployment feasibility

The Dubai VM reported 952 MiB RAM, 482 MiB available, 113 MiB swap in use and 42 GB free disk at
one observation. The running app used 168.3 MiB and Caddy 12.66 MiB in Docker stats. These readings
are not a peak-load test. Train locally and score a bounded shortlist with one thread on the VM.

In a disposable local container based on the existing image, [LightGBM 4.7.0](https://pypi.org/project/lightgbm/)
failed to load without `libgomp.so.1`. Installing Debian `libgomp1` in the test container fixed it.
With a 512 MiB limit and one CPU, a synthetic 50-tree, seven-leaf ranker scored batches of 200 rows
in 0.42 ms median and 0.68 ms p95 over 50 calls. Peak Python process RSS was about 200 MiB including
imports and fitting. The fixture used 1,000 random rows, 24 features, 200 groups of five, and seed 9.
This measures local scoring cost only, with no claim about quality or server speed. Before deployment
test concurrent sessions, cold start, candidate generation, full response latency and memory with all
existing models loaded. Preserve the current fallback and verify the new model file matches the
Docker copy patterns. No production packages, containers, models or rules were changed.

## Reproduce

Run from the repository root with the project environment and bundled data, without Python optimization
so assertions run. A later price refresh can change the results.

```powershell
python -m research.ranking_audit
python -m research.ranking_summary
python -m pytest -q
```

The audit writes `output/ranking-audit/scenarios.csv` and `coverage.csv`. The summary command writes
`summary.csv` and `pilot.csv`. The [summary](summary.csv) and [candidate coverage](coverage.csv)
here preserve this run. The small-catalog tests compare grouped counting with direct enumeration.
