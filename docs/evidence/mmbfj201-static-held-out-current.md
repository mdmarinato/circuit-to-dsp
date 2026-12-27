# MMBFJ201: held-out low-drain DC current check

This offline check uses measurements from one MMBFJ201 specimen at 25 °C.
It does not use the author's fit or model. It checks an approximation of drain
current in a local voltage region, not a complete compressor or exporter.

## Frozen inputs

Primary source: dvhx's [measurement method](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/README.md#measuring-vdsid-curves)
at revision `3e1af0edcf7372a8dedda3b934eb3c130cfdaa83`. The repository includes a
[GPLv3 license](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/LICENSE);
no separate data license was identified. No measurements are included here.

| Curve file | Git blob SHA-1 | Gate bias | Meter | Role |
|---|---|---:|---:|---|
| [vds_id_vgs_0.csv](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/data/MMBFJ201/vds_id_vgs_0.csv) | `a5ad40eb166d8fb5a393465c69e7e92afa589129` | 0 mV | 10.2 MΩ | Fit: 9 points, 1–167 mV |
| [vds_id_vgs_2.csv](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/data/MMBFJ201/vds_id_vgs_2.csv) | `c0f8797d9af36c6cc346bd783c0f43659c5e8c1e` | −350 mV | 1.008 MΩ | Fit: 6 points, 18–188 mV |
| [vds_id_vgs_1.csv](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/data/MMBFJ201/vds_id_vgs_1.csv) | `94ec22bbc3a47e85e2976a2f50fd3f0de6319a37` | −130 mV | 10.2 MΩ | Entire curve excluded from fit; three scored |

## Method and acceptance rule

Before fetching the complete target curve, the fit, test voltages (85, 112,
159 mV), and acceptance rule were frozen. The nominal maximum absolute relative
error must be at most 10%, and the gate-blind mutant must fail that limit.
Prefer exact points; otherwise interpolate linearly between bracketing neighbors
only when both are within 35 mV. If any target cannot be evaluated, the result is
incomplete. All three target points existed exactly.

For each training curve independently, retain `0 < v <= 0.200 V`, where
`v = VDS`. Model the meter as a parallel shunt: subtract its positive
contribution for positive drain voltage, `y = I_measured - v/R_meter`. Fit
`y = g*v + h*v^2` by unweighted least squares, with no intercept. To reproduce
the fit, set `A = Σv²`, `B = Σv³`, `C = Σv⁴`, `D = Σv*y`,
`E = Σv²*y`; then `g = (C*D - B*E)/(A*C - B²)` and
`h = (A*E - B*D)/(A*C - B²)`.

For each coefficient use `(1-w)*coeff_0 + w*coeff_-350`, with
`w = 130/350`. Predict the measured current with the target-loading term
added back: `I_pred = g*v + h*v² + v/R_target`. The mutant sets `w=0`
and leaves all other evaluation conditions unchanged.

## Result

| VDS | Nominal absolute relative error | Gate-blind mutant |
|---:|---:|---:|
| 85 mV | 1.2602% | 24.8552% |
| 112 mV | 0.7273% | 24.5657% |
| 159 mV | 1.2371% | 25.8824% |

The nominal passed, and the mutant failed at all three points. This local
quadratic interpolant is separate from the ngspice bench law and does not
validate its parameters. It is not a blind new source, a lot/temperature or
dynamic validation, evidence for the 2N4117, or a positive Gate 8 intake.
No circuit conversion, audio, or plugin was produced.

## Drain/source reversal: separate exploratory check

The same specimen was also measured with the terminals swapped, as
described in [the author's procedure](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/README.md#measuring-vsdis-curves).
Use the [unchanged reversed curve](https://github.com/dvhx/jfet-model-maker/blob/3e1af0edcf7372a8dedda3b934eb3c130cfdaa83/data/MMBFJ201/vsd_is_vgd_2.csv)
(Git blob `9106d0573bef37cfa464dff957bdde9227752054`). Its header records
25 °C, `R_meter = 10.2 MΩ`, and `VGD = −350 mV`. In the swapped wiring,
positive `VSD = V_S − V_D` makes the original drain the lower-potential
terminal; `VGD` therefore references the same electrical role as
`VGS` in the forward test. Compare magnitudes, not a sign-flipped gate bias.

Before fetching the full reversed curve, freeze the forward −350 mV
coefficients above, using `v = VSD` and adding `v/R_meter` to predict
the measured current magnitude. Include every positive literal sample
within the forward fit's observed support (18–188 mV) and require at least
three points. Do not interpolate, extrapolate, or refit. Passing requires
`abs(I_pred − I_measured) <= max(0.10*abs(I_measured), 2e-6 A)` at every
included sample. The 2 µA floor is a conservative reporting allowance
(1 µA current and about 1 mV voltage printing resolution, with model slope
below 1 mA/V), not a calibrated instrument uncertainty.

Three of the 47 rows qualified, at 45, 93, and 165 mV. Signed errors were
−0.1816%, −0.9128%, and +0.3345%, respectively. All three passed; the maximum
absolute error was 0.9128%, or 0.5203 µA (5.203e−7 A).

This comparison did not use the reversed curve to fit the approximation.
It underwrites neither universal drain/source symmetry nor a prediction of
swapped dynamic behavior. It covers one device at one gate bias and one
temperature, on three low-voltage points, with no independent lot or source
variation. No measurement rows are redistributed.
