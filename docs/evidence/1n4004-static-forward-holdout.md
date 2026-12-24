# 1N4004: independent measured low-current DC holdout

**The nominal model missed the frozen 20 mV gate.** This is a component
measurement comparison, not a clipper, a 1N4148 proxy, or a Gate 8 pass.

Use blueberrye-io's [original forward SMU data](https://github.com/blueberrye-io/diode-iv-measurements/blob/eb3630f1bc57d71ea3b39652beac6ad36ab29a6e/data/1n4004_forward.csv).
Require Git blob SHA-1 `fe85095f498e567125230504580a34e73c512123`
(`git hash-object` on unchanged bytes); do not silently use a newer blob.
The [author's method and license](https://github.com/blueberrye-io/diode-iv-measurements/blob/eb3630f1bc57d71ea3b39652beac6ad36ab29a6e/README.md#license)
identify the Rohde & Schwarz NGU411 source and explicitly license the data
CC BY 4.0. Temperature is not stated. No source rows are redistributed.

## Frozen method

1. Use `v_meas` (V) and `i_meas` (A), not `v_set`. Keep finite
   positive forward-voltage readings at 50 µA ≤ current ≤ 5 mA.
   Sort by measured current, breaking ties by original row order.
2. Fit zero-based even indices. Use only odd indices in the closed
   observed training-current interval for holdout; require at least ten.
3. Minimize unweighted training squared voltage error:
   `V(I)=a*log1p(I/Is)+Rs*I`, with `a>0`, `Is>0`, `Rs>=0`.
   For each trial `ln(Is)` use the two columns `log1p(I/Is)` and
   `I` in ordinary least squares, comparing nonnegative solutions
   including the single-column boundary fits. Search 2048 equal
   intervals over `[-45, ln(0.1)]` for `ln(Is)` (Is in A); refine
   one grid step on either side of the best grid position with 100
   golden-section iterations and require an interior optimum and
   strictly positive `a`. No parameters are optimized on holdout.
4. Require maximum absolute holdout voltage error ≤20 mV. The
   polarity control predicts `-V(I)` without refitting and must
   exceed the same error limit.

## Executed result

23 training and 22 held-out points qualified. Fitted
`a=0.0457239017755 V`, `Is=2.60953937385 nA`,
`Rs=2.33434144649 Ω`. Nominal maximum error **35.7974 mV**,
RMSE 7.6979 mV. The inverted-polarity control exceeded the limit at
every point (918.597 to 1362.548 mV absolute error). The nominal failure
stands. The worst result was the 22nd (last) held-out current, near the
high-current edge of the training support: the model underpredicted by
35.7974 mV. The next-largest absolute error was 2.9089 mV. No points were removed and no parameters were changed after scoring.

The split was held out from this fit, not independently sourced hardware
or a blind new specimen. It does not characterize temperature sensitivity,
reverse leakage, an assembled stage, dynamic response, or the product WDF
implementation. No audio or plugin was produced.
