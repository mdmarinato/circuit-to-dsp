# Generic ideal loaded-blend signal profile

This is an original generic signal-transfer kernel for four
independent normalized voltage inputs and two electrical blend
fractions, with two independent outputs. Fixed assumptions:
ideal amplifiers, nominal 100 kΩ input/summing and potentiometer
resistances, 220 kΩ second-feedback resistance, zero input source
resistance and 100 kΩ hypothetical output load. It does not
model rail saturation, device grade, power supply, physical pot
travel or full hardware. Inputs are finite in [-1,1] and
electrical controls finite in [0,1]; no arbitrary physical
control or device interpretation is inferred.

## Checkpoint 659

[Source](../../circuit2dsp/loaded_blend_profile.py),
[diagnostic](../../scripts/check_loaded_blend_profile_runtime.py)
and [receipt](../../database/source-revision-audits/ideal-loaded-blend-profile-659.json)
compile the generic original kernel to actual Vult JS and
C++ and compare both with independent ideal KCL from the
previously measured loaded-blend boundary. 1125 frames and
2250 scalars per host pass the 2 µV normalized voltage
bound; maximum error 1.06e-12 JS and 1.70e-7 native.
All independent basis outputs are exactly isolated, native
repeat is exact and JS repeat/partition are exactly identical.
Five invalid JS fixture controls and an invalid native control
are refused. This is a standalone diagnostic profile, not yet
a user-facing export, DAW plugin or physical qualification.
The separately measured TL074 high-frequency and null refusals
are not replaced by this ideal result.

## Checkpoint 660: replayable static browser-compatible host

[Builder](../../scripts/build_ideal_loaded_blend_kernel.py)
emits a deterministic static factory from the exact original
Vult source; it does not evaluate or compile arbitrary code
in the browser. The [runtime](../../web/ideal-loaded-blend-runtime.js)
validates and copies the complete four-input/two-control array
before creating a DSP instance. It rejects missing/sparse/accessor
records, nonfinite or out-of-scope values and invalid partition
lengths, returning no partial result. Actual Node tests
compare 100 basis/control cases to independent loaded-divider
arithmetic and verify exact partition/repeat and isolation.
The generated factory is checked byte-for-byte by Python suite
tests. This is a static runtime only; no browser page, DAW
plugin, or physical model is implied.

## Checkpoint 661: four independent example inputs and local CSV

The shared [scoped CSV utility](../../web/scoped-signal-csv.js)
adds an explicit four-channel numerical fixture with distinct
coherent sine-probe pairs (not a recording or music track).
The [ideal blend adapter](../../web/ideal-loaded-blend-csv.js)
requires the exact four-input ASCII CSV header, explicit
48 kHz, bounded ±0.1 V and two finite electrical controls.
It uses the actual static runtime and returns two outputs,
peak/RMS and two-column CSV; the ideal memoryless kernel has
zero algorithmic latency, not the 64-sample translated-model
latency of other scoped references. This narrower CSV
boundary does not change the generic raw kernel bounds.
Six actual Node tests pass, including prior two- and six-output
reference cases, independent channel isolation, refusal
of incorrect rate/header/control and exact repeat.
