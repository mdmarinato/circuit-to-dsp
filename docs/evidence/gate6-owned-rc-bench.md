# Gate 6: owned loaded-RC bench preregistration

Status: protocol only. No physical build, instrument, waveform or acceptance
result has been supplied. Keep this pilot separate from the T-feedback
amplifier and from nonlinear devices. A pass would qualify a single passive
profile and build only, not the broader measured-fidelity gate.

## Build and lock before acquisition

- Start with the [nominal netlist](../../fixtures/gate6/loaded-rc.cir):
  1 kΩ series, 100 nF shunt and 10 kΩ shunt load. Measure Rseries, Rload and
  Cfilter separately before powering the bench; record component readings,
  test frequency, tolerances, meter and calibration date. Save a photo/wiring
  sketch and a distinct as-built netlist and hash. Do not fit component
  values to the response. A separate no-load wiring (remove only Rload)
  is the mutant, not a known-good variant for the loaded build.
- Use a low-voltage generator and a common return. Probe IN at the board
  after the generator impedance; probe OUT across the physical load.
  Record both probe modes, input impedance/capacitance and channel coupling.
  Include any non-negligible loading in the locked model before acquisition.
  If it cannot be represented without changing the supported profile,
  leave the case unqualified. Save the actual captured CH1 stimulus; do not
  substitute the generator dial value.
- Precompute and hash the exported kernel from the as-built netlist.
  Use a separate, same-range loopback calibration to record relative channel
  gain and phase. Keep raw and corrected numbers. Calibration uncertainty
  must be at most 0.10 dB and 0.5° across the acceptance band; repeat or mark
  inconclusive if the setup cannot demonstrate this. Do not tune channel
  alignment or gain using acceptance traces.

## Acceptance data and pass rules

1. Save simultaneous input/output voltage CSV with monotonically increasing
   seconds, using a common sampling clock and DC coupling. At least 20
   settled cycles per sine capture and at least 200 ksample/s. Use 0.20 and
   0.80 Vpp nominal input at 100, 300, 700, 1,100, 1,600, 2,000, 2,500 and
   3,000 Hz; collect three independent sweeps for both levels. Record actual
   frequencies and samples, instrument range, calibration record, and
   immutable hashes. Clipped, incomplete or out-of-range captures are not
   passes. Separate 6 and 12 kHz trials may be recorded as diagnostics only.
2. Fit DC, sine and cosine simultaneously for each channel on the same
   steady portion. Compare complex OUT/IN at the same physical frequency in
   the compiled 48 kHz implementation (no bilinear frequency remapping of
   measurement points). On every qualified row require absolute error
   ≤0.35 dB and ≤2°; between levels the measured gain change must be ≤0.20 dB.
   Report per-run residual, repeatability and all missing rows. Use a
   preregistered steady window of the last 15 complete captured cycles.
3. Capture three rising transitions from 0 V to 0.40 V, keeping 2 ms before
   and 4 ms after the edge and ≥1 Msample/s. Record both channels and the
   measured input edge; use its midpoint for time zero. Compare measured
   final OUT/IN ratio to the locked model within 3% relative and 10–90%
   rise time within 12% relative; a time-domain comparison of the exported
   48 kHz model against the measured input must also show normalized RMS
   error ≤3% of the steady measured output step. Define the comparison
   grid from the measured input time origin at 48 kHz, using linear
   interpolation for both channels. Compute error over −0.25 to +1.0 ms,
   not across the whole acquisition; use the first and last 1 ms of the raw
   capture to estimate the plateaus. Do not fit a per-capture timing offset.
   Report capture and resampling conditions.
4. The no-load control at 100 Hz must differ by >0.50 dB in gain from the
   locked loaded prediction and must not pass the loaded criterion.
   Do not silently rename or change the load if a positive fails.

Preserve the original raw files outside this repository unless there are
clear reuse terms. Retain circuit revision, scope/capture and holdout IDs,
units, sample count, SHA-256, and calibration sidecar with the review.
Do not enter a physical result in the acceptance ledger from this protocol
or a software rehearsal. For general two-channel measurement technique,
see [Rice's transfer-function lab](https://www.ece.rice.edu/~dpr2/elec240/lab3/experiment_3-2/).

## Numerical rehearsal only

On the nominal frozen fixture, run
`python -m scripts.check_gate6_rc_rehearsal` with the local Vult compiler
installed as described in the [build guide](../build.md). This compiles the
loaded circuit and a separate open-load control, computes their impulse
transforms at the eight declared points and compares both against scalar KCL.
No audio files, captures or playback are used. The same-frequency result
is a discretization check against the analog equation, not fit to data.

At 48 kHz the nominal DC gain was 0.9090909091. The maximum nominal
difference versus continuous theory at the same frequencies was 0.08430 dB
and 0.32241°. Compared at the bilinear-mapped frequencies, the maxima
were below 2.4e-11 dB and 7.6e-11°. The open-load control differed from
the loaded case by +0.82489 dB at 100 Hz, larger than both the 0.50 dB
control margin and the 0.35 dB loaded-case limit. These numbers are
software only; no capture, linearity or step acceptance was attempted.

## Check the capture folder before leaving the bench

Use one folder for the normalized trial CSVs and keep the raw instrument
exports and calibration records separately. Print the expected filenames
before capture, then check the folder after each sweep:

```sh
python -m scripts.check_gate6_capture_inventory --list-expected
python -m scripts.check_gate6_capture_inventory ./normalized-trials > trial-inventory.json
```

The inventory covers 48 AC trials (eight frequencies × two levels × three
repeats), three step trials, and one 100 Hz no-load control. It lists missing
trials, invalid file headers, and identical bytes saved under different trial
names, and records each available trial's SHA-256. Extra files such as
loopbacks and 6/12 kHz diagnostics do not count as trials. Exit 0 means the
required trial files were found without duplicates; exit 1 means inspect the
report for problems. Neither means the samples, calibration, locked model,
or physical performance were validated. Keep the sidecar and run the
acquired-capture checks below. The inventory always reports
`acceptance: not_assessed`.

### Optional sample preflight before disconnecting the bench

After the frequency sweeps and step trials, use:

```sh
python -m scripts.check_gate6_capture_inventory ./normalized-trials --check-samples > trial-preflight.json
```

This checks the same 52 files, rechecks the bytes against the inventory
digests, and reports the exact filename when a trial needs attention.
AC preflight checks finite numeric rows, a nearly uniform time axis,
the minimum sample rate, and whether 20 cycles *could* fit within the
allowed frequency band. It does not use the filename as a measured
frequency or calculate gain and phase; even a readable capture may be
too short at its actual frequency. The step trials also go through the
existing rising-step parser, including the required pre/post time window.
The preflight also reports exact repeated IN/OUT voltage pairs under
`duplicate_voltage_samples`, even when their CSV formatting or timestamps
differ. Matching voltage arrays do not count as independent evidence.
Exit 1 means at least one required file or sample preflight failed.
A successful preflight still says `acceptance: not_assessed`. It does
not validate clipping, calibration, actual drive level, repeatability or
the as-built model. Keep those checks for the individual acquisition
and comparison below.

## Inspect an acquired AC CSV

Preserve the original capture and its hash, then export the three numeric
columns as UTF-8 CSV with exact header `time_s,in_v,out_v`. Time is in
seconds, voltages in volts. No interpolation or resampling is needed for
this AC extraction. Supply the independently measured stimulus frequency,
not the nominal dial value (within 0.5% of a declared sweep point):

```sh
python -m scripts.inspect_gate6_scope_csv capture.csv --frequency-hz 1999.8
```

The reader reports the normalized CSV hash, ordered voltage-pair hash,
uncalibrated gain/phase,
peak-to-peak amplitudes, and per-channel fit residuals in volts RMS and as a
percentage of the fitted fundamental's RMS (peak amplitude divided by √2).
This percentage makes it easier to spot a poor fit at different drive levels:
a wrong tone can yield a plausible gain from leakage while most of the signal
lies outside the fit. The percentage can exceed 100%; it is not a clipping
detector, THD measurement, frequency estimator, or acceptance limit.
The reader rejects malformed
rows, nonfinite data, missing/duplicate samples, short or undersampled
captures, and undefined fundamentals. The explicit `not_assessed` result
is not a pass. Inspect clipping and residuals with the raw capture and
calibration sidecar. To apply an independent loopback acquired at the same
measured frequency, channel order, ranges and settings:

```sh
python -m scripts.inspect_gate6_scope_csv capture.csv --frequency-hz 1999.8 --loopback loopback.csv
```

The tool preserves both raw reports and hashes, subtracts loopback gain in
dB, and wraps the corrected phase into [−180°, 180°). Byte-identical
inputs and identical ordered voltage pairs are refused. The pair check
canonicalizes signed zero and ignores timestamps; it does not detect
resampling, truncation or rounded voltage copies. A different hash is
not proof of independence; record hardware settings and provenance. The command
does not verify equal settings, clipping or calibration uncertainty, nor
score the physical gate. Compare only qualified captures against the locked
as-built model.

## Inspect a rising step

Capture the simultaneous IN/OUT step trial described above and export the
same normalized `time_s,in_v,out_v` columns. Run:

```sh
python -m scripts.inspect_gate6_scope_step step.csv
```

The reader estimates both plateaus from the first and last millisecond.
It locates the input's measured midpoint and the output's 10% and 90%
crossings by interpolation, then reports the raw plateau-based final
ratio and output rise time. It refuses undersampling, a missing or
repeated sample, insufficient margin around the input edge, an inverted
step, and repeated threshold crossings instead of choosing a crossing
silently. Inspect repeated or noisy crossings in the original record;
do not filter acceptance captures to make them pass.

This command does not compensate channel delay, test clipping, establish
plateau quality or compare an as-built DSP kernel against measured input.
The physical acceptance record still requires the raw capture, independent
calibration, and the separate 48 kHz reconstruction-error comparison.
The output remains `not_assessed`. Numerical controls recover 0.8 final
ratio and about 219.722 µs rise; they are not physical observations.

## Compare the captured step to the compiled 48 kHz kernel

After separately locking the as-built loaded RC deck and its digest, and
documenting the capture and its timing/gain calibration, run:

```sh
python -m scripts.check_gate6_step_response step.csv --netlist as-built.cir \
  --expected-netlist-sha256 "$LOCKED_NETLIST_SHA256"
```

This opt-in check uses the locked Vult/Node toolchain (`npm ci`).
Supply only the trusted three-component loaded RC model covered by this
pilot. The digest must be the one recorded **before** taking acceptance
data, not one chosen to match a later edited deck. The command converts
the exact deck and compiles the generated kernel. It interpolates both
captured channels on the 48 kHz grid at the measured IN midpoint,
subtracts each first-millisecond baseline, and scores samples −12 through
+48 (61 points). It does not fit a time offset or scale the predicted
output to the observed amplitude. The numeric flag concerns the explicit
3% normalized RMS limit only; the report always has
`acceptance: not_assessed`. It does not verify physical provenance,
calibration, clipping, or the rest of the protocol.

An independent closed-form continuous RC response to an 80 µs linear
ramp produced **0.0490%** reconstruction error through the actual Vult
compiler. The same response delayed by 80 µs reached **13.8108%** and
failed the numerical limit using the identical compiled kernel. A wrong
digest and a hashed but unloaded topology both fail before comparison.
These are numerical voltage controls, not acquired measurements.
