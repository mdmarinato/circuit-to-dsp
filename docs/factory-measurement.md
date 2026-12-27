# Factory fidelity and timing bench

Use this bench for one controlled instrument, compressor and effect, not as a
general fidelity claim for imported schematics. It runs only owned fixtures,
with the same generated portable C99 used by Studio. Requires Python with
NumPy, libngspice, and a POSIX C compiler.

```sh
mkdir -p build
python scripts/benchmark_factory.py --blocks 24000 > build/factory-benchmark.json
```

The JSON records HEAD, tracked dirty state, environment, fixture digest and
measured C99 digest for each row. A4 is a transposition of the steady waveform:
the electrical cadence is validated independently from the playable pitch.
Do not compare the physical oscillator's nominal 1.227 kHz to a MIDI A4.

| Profile | Independent model reference | Timing/latency interpretation |
| --- | --- | --- |
| Schmitt oscillator | ngspice transient edge timing; generated playable A4 FFT after attack | No lookahead; generated note onset is intentionally ramped. Note generation and table preparation are outside the timed sample loop. |
| Feed-forward compressor | ngspice transient at 48 kHz, independently integrated, including attack/release and loud burst error | No lookahead or delay line. The gain applied to each signed input sample uses the detector state from before that sample. |
| Antiparallel drive | ngspice 27 °C DC transfer at 801 levels; one coherent tone compares aliased/nonharmonic energy to the untreated instantaneous transform | No lookahead. ADAA uses a two-sample interval; the local small-step midpoint is effectively half a sample, not an integer transport delay. The harmonic amplitude ratio is only the 2nd and 3rd bins at this test frequency, not a broadband THD claim. |

The timing run processes 64 mono frames per block at 48 kHz (1.333 ms per
block). After 1,024 warmup blocks it pairs an outer monotonic wall bracket
and an inner thread CPU clock bracket around each block. A count of
wall-only crossings separates elapsed deadline misses from instances of CPU
time alone crossing the budget. Wall time includes scheduling/preemption,
clock-call overhead and other interruptions. The clocks are not free: the
report includes 1,024 empty brackets as context, not a subtracted correction.
The elapsed-minus-CPU distinction is not a measurement of scheduler
latency alone. The driver and generated kernel use separate compilation
units without LTO, and every output sample is consumed outside the bracket.

To inspect the drive alone, run with `--profile drive`. Compare idle and
contended runs on the same logical CPU if practical and note the conditions.
These results do not measure browser scheduling, DAW/plugin buffering, host
latency compensation, multichannel CPU, other machines, or interface
round-trip. A good p99 does not prove an audio host is safe at 64 frames.
Wall-clock misses still matter to a host even if the algorithm itself did
not consume the budget.

## Physical validation, when a matching unit is available

1. Record circuit revision, measured values/device model where known, controls,
   levels, sample rate, load and measurement temperature. Connect only
   documented signal-level outputs to a suitable input; check headroom with
   low-level tones before the main tests. Disable automatic gain, effects and
   resampling. Record a direct loopback at the same routing and settings.
2. For an oscillator, capture a stable note/cycle and a separate startup.
   Measure cadence, duty, tuning versus declared controls, and harmonic
   amplitudes. Keep a physical tuning match separate from software MIDI
   transposition.
3. For a compressor, record aligned dry/wet level steps and bursts at known
   levels, including two overloads of different durations and the same probe
   after each. Compare gain curves, attack and both early and late recovery.
   Do not infer optical cell behavior from these behavioral models.
4. For a drive, capture low-level frequency/phase and coherent tones at
   several levels; inspect harmonic amplitudes and the noise floor without
   peak-normalizing either take. Report interface loopback separately.
5. Save original takes, settings and aligned comparison. Report raw delay and
   any sample offset used for alignment rather than baking it into the DSP
   claim. If no matching physical reference was measured, mark hardware
   validation pending. None of the three bench rows asserts physical parity.

### Optional local capture receipt

For a matching unit and a locally authorized capture directory, run
`python scripts/check_physical_capture_evidence.py path/to/receipt.json`.
The [parser fixture](../tests/test_physical_capture_evidence.py) demonstrates
all receipt fields with inert text, not actual measurements. Keep the
receipt and all referenced artifacts local; paths are relative to the
receipt and each artifact is checked against its SHA-256. A missing artifact, symlink in an artifact path, hash mismatch, reused
measurement ID, or reused file content invalidates the receipt. The output field `receipt_sha256` binds the exact
receipt JSON bytes, including inline criteria and declared timestamps;
`model_sha256` and `limits_sha256` identify the two referenced artifact files,
not the declaration. None of these hashes authenticates a timestamp or
proves that held-out measurements were excluded from fitting.

Record the as-built revision and unit, the specific model file, stimulus,
load, controls, routing, and calibration record with uncertainty in the
same units as the predeclared limits. Preserve the frozen limits file
before capture, and keep each fitted input/output pair separate from its
held-out pairs. The checker compares the declared UTC order and requires
at least one held-out capture, but does not prove when a file was created
or whether held-out data were actually unavailable to the fit.

This check does not inspect waveform contents, evaluate limits, verify the
fit, authenticate measurements or claim hardware fidelity. It always
reports hardware, fit and independence as unverified. An operator must
confirm provenance and bench results separately. Do not use synthetic,
simulated or missing evidence to close the physical validation gate.

### Experimental local numerical voltage comparison

After a local receipt passes validation, choose one held-out ID and run
`python scripts/compare_physical_voltage.py RECEIPT.json HELD_OUT_ID PREDICTION.csv`.
Input and output must be separate same-acquisition files with exact
`time_s,vin_v` and `time_s,vout_v` headers. Supply a local prediction with
`time_s,vout_pred_v` from the frozen model, using the same sample grid.
All numbers are already in calibrated seconds and volts. The receipt
must declare `time_grid_error_s <= … s` and
`max_abs_voltage_error <= … V` with uncertainties in the same units.
Comparison makes no alignment, calibration, fitting, padding or resampling.

The CLI compares timestamps and acceptance thresholds as exact rational
values of bounded decimal inputs (equivalent forms such as 1.0 and 1e0
are equal). Inputs are limited to 32 significant digits, decimal exponent
−48 to +24, and nonzero adjusted exponent −36 to +9. JSON reports
display values rounded to binary64; the status is decided before rounding.
It checks timestamp agreement, increments and cumulative clock
against the frozen tolerance; limits are 32,768 data rows and 2 MiB per
trace. It reports matched when error plus uncertainty is within the limit,
outside when error minus uncertainty exceeds the limit, and indeterminate
otherwise. Hashes bind the compared prediction and receipt, but do not
prove that the prediction came from the referenced model. A numeric result
is conditional on the recorded experiment and calibration. It never
confirms hardware provenance, independent holdout, or hardware fidelity.
