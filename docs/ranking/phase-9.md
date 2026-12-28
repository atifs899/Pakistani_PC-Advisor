# PC Advisor build ranking experiment and viva guide

## Demo in one minute

Open PC Builder, choose Gaming, enter Rs. 135,000 and leave the reserve on Auto.
Allow used parts, choose the automatic board and restore hidden offers. Look at
**Compare ranking methods**. With **ML-assisted ranking** on, switch from
**Price-assisted** to **Learned ranking (experimental)**. Turn the toggle off for rules.
Choose an alternative to update the shopping list and all totals. Under
**How this combination was chosen**, look for the largest model score contributions
when the selected build differs from the performance build.

In the bundled snapshot this scenario has 110 sampled candidates. Rules and the price
bonus choose Rs. 110,990 of parts. LambdaRank chooses Rs. 109,278. With the same
Rs. 22,500 reserve, the planned totals are Rs. 133,490 and Rs. 131,778. The second
choice trades processor and graphics performance for more RAM. A lower price alone
does not establish a better gaming experience. No game FPS was measured.

## What the ninth model does

1. The builder checks eligibility, user exclusions, board and memory support, and
   minimum specifications. It computes the performance winner A and price-assisted
   winner B. The original five workload profiles and spending rules still apply.
2. A deterministic sampler retains A and B, then varies platforms and spending
   priorities. It samples from price-sorted options that leave enough for the other
   parts. A's subtotal caps every option. Sampling up to 200 limits runtime but
   cannot guarantee the best combination across the entire catalog.
3. Each row has 71 numeric features including workload interactions, hardware,
   capacities, stock evidence, listed prices and estimate gaps. Price estimates
   come from the existing eight component models. Each part uses its applicable
   predictor. Missing estimates and known used parts have a zero gap and a mask.
   The hardware names, URLs, hand-coded performance score and target do not enter
   the feature matrix.
4. LightGBM learns to order options within a request. The full model uses
   LambdaRank with up to 90 boosting rounds, 15 leaves per tree, learning rate
   0.06 and one worker. Each tree adjusts scores to improve ordering. These are
   relative scores, not probabilities. Ties favor lower parts cost. The interface
   skips alternatives differing only by board, so fewer than three can appear.
5. The model scores the entire sampled list when selected. The existing price bonus
   does not get added to its score. If the model cannot load, the UI falls back
   to B and displays a warning. The explanations compare tree contributions for the
   selected option with A. Their units are model score points, not real-world gains.

## Training data and evaluation

The local experiment uses the December 16–19, 2026 catalog. No external store
or cloud calls are necessary. Each request groups candidates by workload, budget
and used-part preference. The training script reserves 20 separate pilot requests.
It excludes infeasible and single-candidate groups. The final demonstration fit
uses 344 groups and 66,784 rows. Many rows reuse the same components.

**All labels in the bundled model are simulated.** The proxy in
[ranking_data.py](../../ml/ranking_data.py) rewards different mixes of benchmark scores
and capacity by workload, discounts spending and store count, and rewards explicit
stock and NVMe. For example, its office policy caps the benefit of processor
performance and penalizes spending more strongly. Within each request, calculate
the difference from the best proxy value. A difference up to 0.08 gets grade 4,
up to 0.35 gets 3, up to 0.85 gets 2, up to 1.6 gets 1 and anything larger gets 0.
These thresholds are design assumptions. They share signals with the existing rules,
so the experiment measures fit to one policy. It cannot establish buyer preference.

The evaluation fit used 162 groups after buffering and purging. Test budgets were
Rs. 110k–140k and Rs. 300k–350k inclusive. Adjacent 10k bands were excluded from
training. Both used settings stay together. Exact held-out model combinations were
removed from training. The 70 test groups are 35 workload/budget pairs with two
condition filters. They share a catalog and upstream price predictors. There is no
future-market holdout. Final refitting after evaluation includes those groups.
All comparisons below use the earlier held-out predictions.

| Method | NDCG@3 | Top grade hit | Pairwise agreement |
|---|---:|---:|---:|
| Performance rules | 0.9033 | 80.00% | 96.34% |
| Price-assisted | 0.8713 | 81.43% | 96.14% |
| Standardized linear Ridge | 0.6515 | 48.57% | 87.80% |
| Ranker without spend and price features | 0.8028 | 58.57% | 86.03% |
| Ranker with listed prices | 0.8057 | 65.71% | 89.68% |
| Ranker with listed prices and estimates | 0.7867 | 64.29% | 87.61% |

NDCG@3 discounts lower positions using log base 2 and gains of 2 raised to the
grade minus one. A top-grade hit accepts any tied highest grade. Pairwise agreement
excludes equally graded pairs. The metrics average groups, not individual builds.
They use the raw ordering before UI deduplication. [Per-request scores](holdout.csv).

| Usage | Test groups | Rules NDCG@3 | Price-assisted | Full ranker |
|---|---:|---:|---:|---:|
| Gaming | 14 | 0.974 | 0.974 | 0.933 |
| Video editing | 10 | 0.977 | 0.976 | 0.929 |
| 3D rendering | 10 | 1.000 | 1.000 | 0.992 |
| Programming | 18 | 0.707 | 0.695 | 0.839 |
| Office & study | 18 | 0.950 | 0.839 | 0.428 |

The full ranker did best among these three for programming and struggled most
with office tasks. Removing price prediction features improved overall NDCG in
this run. Neither observation proves the same pattern would hold for buyers.
The learned model remains optional. Prefer independent feedback over tuning
further against the same test groups.

## Safety and runtime

The [910-request grid](grid.csv) tests five workloads, 91 budgets and both
condition filters. Of 806 feasible requests, 746 showed three options and 60 showed
one. The remaining 104 had insufficient funds. The ranker changed 154 first choices
relative to A and 136 relative to B. There were no tested spending or platform
violations. The median time for builder plus learned selection was 84 ms and
the 95th percentile was 157 ms on the local machine after advisor loading,
excluding frontend rendering. This grid includes training scenarios. It measures
behavior and safety, not generalization. Check physical fit, BIOS, power supply,
availability and checkout prices separately.

## Reproduce locally

Use the repository root and the Python environment from the README. The bundled
ranker works without regenerating the dataset. On Linux install libgomp1 for
LightGBM. The Dockerfile includes it. Keep training and review on the host.

```powershell
.venv/Scripts/python.exe -m streamlit run app.py --server.port 8503
```

The following commands regenerate local experimental files. Archive any reviewer
snapshot and votes first. Regenerating the groups changes the choices if prices
change. Training without ratings replaces the bundled simulated model.

```powershell
.venv/Scripts/python.exe -m ml.ranking_data
.venv/Scripts/python.exe -m ml.train_ranker
.venv/Scripts/python.exe -m research.check_ranker
.venv/Scripts/python.exe -m pytest -q
```

The generated groups, evaluation and grid live in the ignored folder
`output/ranking`. The serialized model is `models/build_ranker.json`. Refresh the
ranker separately after component updates. The eight price estimators still use
the existing component pipeline.

## Independent review

Run the review app locally after generating the dataset.

```powershell
.venv/Scripts/python.exe -m streamlit run review_builds.py --server.port 8504
```

Use three independent reviewers with separate anonymous codes. Give each person
the same snapshot. The app shuffles five options per scenario and hides model
identity. Reviewers can abstain or give equal ratings. Save each scenario before
switching and download the CSV before closing the tab. Keep the files private
under `output/ranking`. Codes cannot prove independence. Do not create ratings
on behalf of absent reviewers.

```powershell
$votes = (Get-ChildItem output/ranking/ratings_*.csv).FullName
.venv/Scripts/python.exe -m research.review_results @votes
.venv/Scripts/python.exe -m ml.train_ranker --ratings @votes
```

The first command compares the original systems on the blinded five-option lists.
It reports pair agreement, ties and the proposed pilot gate of 16 informative groups
and 70% reviewer agreement on non-tied comparisons. The pilot deliberately includes
some disagreements, so results are exploratory. Only groups with three distinct
ratings per option from different reviewer codes and nonconstant median grades
enter the comparison. Duplicate votes and unknown build IDs raise an error.

The second command needs at least ten such groups. It writes a separate,
unevaluated reviewer model. For a private trial in a new terminal use

```powershell
$env:PC_RANKER_PATH = "output/ranking/reviewer_ranker.json"
.venv/Scripts/python.exe -m streamlit run app.py --server.port 8505
```

A pilot model still needs a fresh independent test before any release. Never report
the simulated metrics as satisfaction, gaming FPS, price prediction accuracy or
proof that a learned ranking beats the rules.
