# Scoped Attenuverter capture workflow (experimental)

This is a **numerical comparison conditioned on an operator declaration**,
not hardware certification. The existing scalar receipt checker and comparator
remain unchanged. The only supported model here is the exact previously
reviewed fixed dual Attenuverter native reference: nominal ±12 V, J1/J3/J2
patched, gain resistance fractions 0.1 and 0.9, ideal zero-ohm patched input
source, 100 kΩ external output load on each output, 48 kHz base and 384 kHz
internal rate, 64 samples model delay. It is AC-deviation only, not an original
vendor whole-device model, raw DC voltage model or plugin. A real fixture's
as-built source/load impedances, controls, normal contacts and deviations from
these idealized model boundaries must be independently documented, not assumed.

## Preparation and identities

Use a trusted checkout and the normal pinned compiler/toolchain. Generate the
canonical model descriptor, then freeze it as an artifact in the local receipt
directory:

```sh
python -m scripts.scoped_capture_attenuverter > model.json
```

The descriptor includes the exact source, harness, source/portability/simultaneous
receipt identities, original compiled host identity and trace witness. Hash the
actual bytes (SHA-256). This command generates **no capture and no calibration**.

Before collecting a held-out pair, freeze a JSON limits record with these exact
fields:

- `version`: 1; `kind`: `scoped_attenuverter_capture_window_plan`.
- `model_sha256`: hash of the generated model descriptor.
- `sample_rate_hz`: 48000; `frames`: declared full frame count (2–65536).
- `input_channels`: `["in1","in2"]`; `output_channels`: `["out1","out2"]`,
  ordered and case-sensitive.
- `voltage_semantics`: `declared_ac_deviation_v`.
- `window`: object with integer fields `start`, `count`,
  `transport_delay_samples`, `model_delay_samples`. The model delay is exactly
  64; transport delay is separately measured and declared, never chosen by
  searching for a better score. Start/count refer to the shared input clock.
  Keep all warm-up frames and enough post-window frames for both offsets.
- `criteria`: exactly `time_grid_error_s`, `out1_max_abs_voltage_error`,
  `out2_max_abs_voltage_error`. Each value is an object with `operator` set to
  `<=`, a nonnegative numeric `value`, and `unit` set to `s` for the clock and
  `V` for each voltage. The clock tolerance must be strictly below half a
  sample. Use actual preregistered criteria; the synthetic diagnostic limit is
  not a physical acceptance limit.

Use the existing operator-declared physical-capture receipt schema with the
model descriptor as `model`, this frozen plan as `predeclared_limits.record`,
and the same three criteria as `predeclared_limits.criteria`. A held-out
capture must postdate the limits freeze and declared calibration. Fit artifacts
and held-out artifacts cannot reuse paths or identical bytes.

The hashed `calibration.record` is a JSON declaration with exactly:

- `version`: 1; `kind`: `scoped_attenuverter_calibration_declaration`.
- `instrument`, `performed_utc`: match the receipt's calibration.
- `clock_id`: documented common acquisition clock; `channel_mapping`: keys
  `in1`, `in2`, `out1`, `out2` with distinct actual instrument channel
  identifiers. This adapter does not support independent sample clocks or
  channel-specific timing correction.
- `transport_delay_samples`: the separately measured integer transport delay
  matching the plan; `transport_basis`: documented measurement method.
- `voltage_semantics`: `declared_ac_deviation_v`; `baseline_method`: documented
  AC-deviation baseline measurement/construction. The comparator never subtracts
  or estimates baseline, DC offsets or gain.
- `uncertainty`: exactly the same three keys as the plan criteria; each uses
  a nonnegative numeric `value` and its matching SI `unit`. The same
  uncertainties must be in the receipt calibration object. Instrument records
  and uncertainty derivation remain the operator's responsibility.

Do not construct a physical receipt from example or simulated data. A provenance
field is a declaration, not evidence that the operator's claim is correct.

## Capture and run

Record input and output as separate ASCII SI CSV files on an identical shared
timestamp grid: `time_s,in1_v,in2_v` and `time_s,out1_v,out2_v`. Preserve
all samples including warm-up, exact named lanes, and enough tail frames.
Inputs must remain within the explicit ±0.1 V model range. No resampling,
normalization, missing-lane filling, automatic alignment or gain/offset
correction is performed.

Hash the actual files in the held-out pair of the receipt. Then run:

```sh
python scripts/check_physical_capture_evidence.py receipt.json
python scripts/compare_scoped_physical_capture.py receipt.json HELD_OUT_ID
```

The comparison tool rechecks the receipt, model, frozen plan, calibration
declaration, full trace identities, time grid and exact compiler witness. It
runs the trusted native model on all held-out input frames from zero state,
scores only the predeclared window and checks the receipt again on completion.
It accepts no external prediction argument. Per-lane verdicts are matched,
outside or indeterminate after applying the declared uncertainty. The report
carries hashes of the actual input, prediction, model, plan, calibration and
receipt; no arbitrary third-party predictor is substituted. Nonzero exit means
the requested comparison was refused, not that physical mismatch was measured.

Even a numerical match keeps all hardware, fit, independence, calibration and
whole-circuit verification flags false. No physical certification is performed.

## Synthetic rehearsal evidence

[Checkpoint 402](../../database/source-revision-audits/len-attenuverter-scoped-capture-rehearsal-402.json)
records the separate synthetic rehearsal: an actual ngspice translated-model AC
phasor reconstruction compared to the actual qualified native runner on 52,864
input frames, with the full 48,000-frame settling interval and a 4,800-frame
scoring window. Worst errors were 1.020 µV and 0.465 µV against a fixed 30 µV
**synthetic diagnostic** limit. Both deliberately swapped lanes and one-sample
transport or model shifts fell outside; swapped headers refused. This is not
an actual hardware transient or calibrated physical capture.

For new capture work, see the [fixed multiport model workflow and strict version 2
frozen setup option](scoped-multiport-capture-workflow.md). The compatible
version 1 instructions above do not bind setup metadata to the frozen limits.
