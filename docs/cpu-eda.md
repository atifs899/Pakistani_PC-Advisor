# CPU price analysis · December 2026

The December 16 dataset contains 85 distinct CPUs. Median advertised price was PKR 77,499. The middle half ranged from PKR 46,999.50 to PKR 97,999.

## Is a linear baseline useful?

Yes. Pearson correlation between Blender score and price was 0.864. In each of 85 folds, one model was held out while the others supplied both a straight-line estimate and a median baseline. The line reduced mean absolute error by 53%. Its pooled held-out R² was 0.719 and RMSE was PKR 23,273. These diagnostics cover unseen model names within the same snapshot. A later snapshot is needed to assess price drift.

| Subset | Models | Linear MAE (PKR) | Median MAE (PKR) |
| --- | ---: | ---: | ---: |
| All | 85 | 15,443 | 32,965 |
| Multiple stores | 56 | 12,842 | 33,177 |
| Explicit stock | 62 | 13,904 | 36,540 |
| Both criteria | 54 | 12,535 | 33,051 |
| Inside price fences | 83 | 14,114 | 29,937 |

Each subset was evaluated independently. Its model mix and price range change, so the smaller errors alone cannot establish that filtering improves generalization.

## Listings to review

The upper price fence was PKR 174,498.25 using inclusive quartiles and 1.5 times the interquartile range. Both observations remain in the data.

- Ryzen 9 9950X3D2 at PKR 295,000 had one store and three benchmark runs. Its held-out estimate was PKR 170,789. Seek another independent listing before relying on that price.
- Ryzen 9 9950X3D at PKR 174,500 exceeded the fence by just PKR 1.75. The threshold alone gives little reason to discard it.

The Intel Core i9-14900F also deserves attention. The benchmark-only line underestimated its price by PKR 70,133 despite its price falling inside the fences.

## Phase 6 recommendations

The median for 35 AMD CPUs was PKR 54,249.50 versus PKR 84,249 for 50 Intel CPUs. Their median scores also differed (214.4 and 300.7). Compare brands at similar performance before drawing conclusions about premiums.

Cores and threads correlated at 0.85. Both thread count and boost clock correlated with score at about 0.83. Start with the score baseline, then test release year and brand. Compare those results with a standardized Ridge regression including hardware features. Fit preprocessing within each fold. Socket is categorical and LGA1151 appears only once. Test whether it improves errors on held-out CPU families.

Rebuild the interactive report using `python -m ml.report` with the [local training inputs](cpu-training.md). No fitted model is saved.
