# Exact multiport comparison, with an optional frozen setup declaration

The existing [Attenuverter workflow](scoped-attenuverter-capture-workflow.md)
describes the receipt structure, timestamped SI trace and numerical scorer.
The same comparator now recognizes exactly five fixed model descriptors across four circuit families.
It does not accept a caller-selected executable or an arbitrary set of model
conditions. All remain small-signal references, with physical and whole-device
qualification unverified.

| Descriptor command (trusted checkout) | Fixed conditions | Ordered input / output lanes |
|---|---|---|
| `python -m scripts.scoped_capture_adder` | ±12 V; all six inputs patched; source 470 Ω, output loads 5.6 kΩ and 100 kΩ | in1–in6 / out1, out2 |
| `python -m scripts.scoped_capture_attenuverter` | ±12 V; all three specified jack contacts patched; fractions 0.1, 0.9; ideal 0 Ω source, 100 kΩ external output loads | in1, in2 / out1, out2 |
| `python -m scripts.scoped_capture_bus_driver` | ±12 V; both inputs patched; closed switch; source 1 kΩ; explicit four bench loads from descriptor | in1 (CV), in2 (gate) / cvfront, cvbusbuffer, gatefront, gatebusbuffer, buscv, busgate |
| `python -m scripts.scoped_capture_filter2 --Q-fraction .2` | ±12 V; both inputs patched; LP only; frequency fraction 0.8, Q fraction 0.2, gain fraction 0.25; 1 kΩ source, 100 kΩ load | in1, in2 / out1, out2 |
| `python -m scripts.scoped_capture_filter2 --Q-fraction .8` | same fixed LP conditions except Q fraction 0.8 | in1, in2 / out1, out2 |

Each command emits only the exact model descriptor to stdout. Every model uses
a 48 kHz base rate, 384 kHz internal rate and exactly 64 base samples of model
delay. For the Bus Driver, closed switch aliases buffer and external terminal
observations **in the specified model**. No physical bus interaction, gate
threshold, power-current or dynamic switch qualification is granted.

The plan kind is `scoped_<model>_capture_window_plan`, calibration declaration
kind `scoped_<model>_calibration_declaration`, and setup declaration kind
`scoped_<model>_setup_declaration`, where `<model>` is one of `adder`,
`attenuverter`, `bus_driver`, `filter2_lp_q02`, or `filter2_lp_q08`. Filter2 plans
require a score start of at least 48,000 samples, preserving prior short-settle
refusals. This is a bounded settled reference, not an arbitrary-waveform or
startup qualification. No DC offset correction is inferred. Each plan and calibration must list every exact
input and output lane. The criteria are `time_grid_error_s` and exactly one
`<output_lane>_max_abs_voltage_error` for each output. For each CSV, append
`_v` to the lane name and prepend `time_s`. A physical observation point
cannot be inferred from a numerical header or from aliased model values.

## Strict version 2 freeze

For new operator-supplied capture work, prefer the version 2 frozen window plan.
In addition to the version 1 fields:

- Set `version` to 2 and include `frozen_utc` exactly matching the receipt
  `predeclared_limits.frozen_utc` timestamp (UTC, seconds, trailing Z).
- Add `frozen_artifacts` with precisely `as_built_sha256`, `calibration_sha256`
  and `setup_sha256`. These are hashes of the actual as-built artifact, the
  calibration declaration and the structured setup/procedure declaration.
- The calibration and setup must be declared no later than the freeze; the
  held-out pair must follow it. Hashes and operator-declared timestamps are not
  independently authenticated historical timestamps.

The receipt's `protocol.procedure` file is the explicit setup declaration, with
exactly these fields:

- `version`: 1; `kind`: model-specific setup declaration kind above;
  `recorded_utc`: UTC declaration timestamp.
- `model_sha256`, `as_built_sha256`, `as_built_revision` and `unit_id`:
  match the frozen model and actual as-built artifact and receipt labels.
- `conditions`: match the selected held-out pair conditions text.
- `stimulus`, `load`, `controls`, `routing`: match the receipt protocol
  declarations.
- `measurement_points`: one distinct actual physical point identifier per
  input and output lane. Do not substitute two aliased model values for two
  physical points or invent an observation location.
- `actual_source_load_basis`: documented source/load measurement or evidence
  basis. `model_boundary_deviations`: explicit discussion of differences
  between the actual setup and the declared model conditions.

The comparator binds these declarations without interpreting them as a physical
certification. It cannot prove that the operator's notes are truthful, that the
measurement points are actually connected as labeled, or that a timestamp was
recorded at the stated time. It performs no implicit baseline correction or
resampling.

```sh
python scripts/check_physical_capture_evidence.py receipt.json
python scripts/compare_scoped_physical_capture.py receipt.json HELD_OUT_ID --require-frozen-setup
```

The strict switch refuses version 1. Without it version 1 is retained for
compatibility with an explicit `setup_metadata_bound: false`; version 2 always
performs the binding. Rehashing a changed calibration or procedure in the
receipt without changing the frozen plan fails. Changing the plan itself is a
different declaration, not proof a prior frozen record was preserved.

## Separate synthetic evidence

Independent translated-model AC phasor reconstruction, new disjoint tones per
input, actual qualified native prediction, full 52,864 input samples and an
explicit 48,000-sample warm-up followed by 4,800 scored samples. At the same
30 µV **synthetic diagnostic** limit:

- [Attenuverter CP402](../../database/source-revision-audits/len-attenuverter-scoped-capture-rehearsal-402.json):
  2/2 matched, worst 1.020 µV.
- [Adder CP413](../../database/source-revision-audits/len-adder-scoped-capture-rehearsal-413.json):
  2/2 matched, worst 1.054 µV.
- [Bus Driver CP414](../../database/source-revision-audits/len-bus-driver-scoped-capture-rehearsal-414.json):
  6/6 matched, worst 0.194 µV. Both one-sample shifts and cross-CV/gate swaps
  failed all six observation limits; the simple reversed-value permutation
  failed only two due to aliased or near-identical values. Four numerically
  matched; this ambiguity is retained. Reversed named headers were refused.

- [Filter2 CP422](../../database/source-revision-audits/len-filter2-scoped-capture-rehearsal-422.json):
  two existing fixed LP profiles, 4/4 observations matched, worst 0.006256 µV.
  Both one-sample controls and swapped values failed all four diagnostic
  observations; swapped headers refused. Prior short-settle and raw DC/startup
  limitations remain, no BP/HP or new control setting qualified.

This is synthetic steady-state reference evidence only, not an actual transient
measurement or any operator-declared physical receipt. Independent physical
capture and as-built verification remain separate.
