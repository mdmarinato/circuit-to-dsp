# Forward fits are not reverse calibration

This audit uses independent measured component CSVs from
[blueberrye-io/diode-iv-measurements](https://github.com/blueberrye-io/diode-iv-measurements/tree/eb3630f1bc57d71ea3b39652beac6ad36ab29a6e),
published under CC BY 4.0. Only the three named CSVs are used; none are
bundled. The project describes an NGU411 source-measure instrument.
Temperatures and revision-matched repeated captures were not established.

Apply the [frozen forward protocol](1n4004-static-forward-holdout.md)
unchanged to 1N4004 and SB560: 50 µA to 5 mA, even current-sorted indices
for fit, the odd indices inside training support for scoring, and a
20 mV peak limit. The fit is a positive Shockley log term plus a
nonnegative series resistance, without reverse points.

| Device | Training / held-out | Peak absolute error | 20 mV limit |
| --- | ---: | ---: | --- |
| 1N4004 | 23 / 22 | 35.797 mV | Failed |
| SB560 | 13 / 12 | 25.487 mV | Failed |

The worst held-out acquisition for each device occurs during increasing
measured voltage, but its measured current drops to 55% (1N4004) or 52%
(SB560) of the immediately preceding source row. The following current
rises to 2.24× or 2.84× the worst row. This does not identify the cause,
justify dropping a point, or establish repeatability. Both failures stand.
A new sweep with range and settling metadata is the appropriate follow-up.

For SB560, over the 40 qualifying reverse readings between roughly −0.5 V
and −20 V, the measured magnitude was 1.025 to 3.291 µA. The forward fit
alone imposes a reverse saturation magnitude of at most 0.817 µA under
its own ideal law. All 40 measurements exceeded that bound; even the least
discrepant point is at least 0.208 µA away. This is a test against the
forward-fitted law, not against a more complete SPICE model, and not a
claim about the same specimen under controlled temperature.

Supply the original `1n4004_forward.csv`, `sb560_forward.csv` and
`sb560_reverse.csv` from the linked revision in a folder and run
`python -m scripts.check_measured_diode_direction /path/to/csvs`.
The command checks exact SHA-256 values. A completed report may contain
failed criteria; it is not product qualification. No runtime model was
changed and no audio, hardware actuation or whole-circuit conversion was run.
