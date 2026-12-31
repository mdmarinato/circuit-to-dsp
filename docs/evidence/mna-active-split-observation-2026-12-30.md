# Active split-observation diagnostic

The [preregistered seven-observation follow-up](mna-active-split-observation-preregister-2026-12-30.md)
uses the original ordered-state scalar source for both the
8192-sample impulse and 4096-sample nonimpulse inputs. Two
diagnostic-only Vult variants select one final observation word
each, changing only the return expression. Each runs in its
own zero-state context with the same pinned native binary32
harness. Their results are summed externally in binary64.

All 14 original scalar source/compiled identities, input and
netlist hashes, native waveform peak-pair witnesses and nearest
binary32 floor witnesses are identical to their recorded
checkpoint 42 impulse and checkpoint 45 nonimpulse evidence.
All eight expected scalar waveform refusals remain refused.
All 14 externally summed pairs, when rounded back to binary32,
are byte-identical to their original native scalar traces.

| Capture | Original scalar waveform gate | External paired observation |
| --- | ---: | ---: |
| Unit impulse | 2/7 | 7/7 |
| Step/noise | 4/7 | 7/7 |
| Total | 6/14 | 14/14 |

The maximum recovered voltage observation discrepancy from the
original scalar JavaScript is 1.059e-8 V/V, versus an original
raw-node scalar refusal as high as 2.555e-6 V/V. The maximum
paired current discrepancy is 5.139e-12 A/V. The same
1e-7 V/V and 1e-9 A/V native waveform bounds are used.
All 14 external observations also meet the independent full-MNA
time-reference comparison; its worst normalized error ratio is
below 0.326 and maximum original-equation residual below 1.089e-19.
Negating only the low word causes all eight scalar-refused
observations to fail their waveform criterion (ten of fourteen
total controls detected).

This supports the prior scalar representability-floor attribution:
the existing internal pair retains numerical information that the
single binary32 output cannot represent. It does **not** recover
the refused normal scalar output or qualify a new audio-export
format. The reconstruction is an external diagnostic witness, not
a simultaneous multi-output DSP. No original scalar source,
threshold, product receipt, CLI or default model changes.

    python -m scripts.check_mna_active_split_observation
    python -m unittest discover -s tests -p test_mna_active_split_observation.py -v

Three focused tests passed, including an exact scalar round-trip
negative control that still misses the paired waveform bound.
The full report stores the sources and compiled artifact hashes,
all separate high/low/paired trace identities and peak witnesses.
No hardware or DAW behavior was measured.

## Reconciled split observation evidence

The extended compact report uses `split-observation-v2`. At every
recorded peak, normalized-error peak and terminal index it retains
the actual native high/low words, scalar output, scalar JS value
and independent full-MNA reference sample. The verifier re-derives
the external sum, low-sign mutation, nearest and reconstructed
binary32 projection at those indices. It regenerates the fixed
source variants and input identities, independent reference trace
and residual; checks source/compiled identity shapes, physical-unit
limits, witness hashes, sample arithmetic and every scalar/pair
decision; and preserves the original eight scalar refusals.

It can also compare the 14 original scalar identities and witnesses
with the earlier impulse and nonimpulse reports. The complete prior
comparison and optional local remeasurement both passed on the
enhanced report: 6 scalar-qualified, 14 pair-qualified, 14 exact
round-trips, 10 detected sign-control mutations, and all 14 prior
scalar matches. Independent remeasurement reproduced the entire
report exactly. Six focused tests passed, exercising malformed or
changed source, sample, hash, decision, population and prior
witness controls.

    python -m scripts.check_mna_active_split_observation > split.json
    python -m scripts.verify_mna_active_split_observation split.json
    python -m scripts.verify_mna_active_split_observation split.json --prior-impulse active-ordered.json --prior-nonimpulse active-nonimpulse.json --remeasure

The static verifier reconciles compact samples and recorded
identities, not the unrecorded values of every high/low trace or
the authenticity of an outside report. Remeasurement independently
regenerates the exact study locally; it never executes supplied
source. The normal scalar output, all its refusals and product
scope remain unchanged.

## Complete split-observation trace artifact

The optional `--trace-file` records the five actual finite vectors
(JS scalar, native scalar, native high, native low, independent
reference) for all fourteen attempts. The fixed order is target
then impulse/nonimpulse, with 8192/4096 little-endian float64 samples
respectively. This is 70 traces and 3,440,640 bytes. The artifact
is created only at a new path and the report binds its format,
exact byte length and SHA-256.

Full-trace verification regenerates the original source and
independent full-MNA reference, checks every native sample is
binary32 representable, and re-derives **all** compact peak,
sample, decision and trace witnesses from the supplied vectors,
including the pair sum and scalar round-trip, without compiling
supplied code. A separate complete remeasurement reproduced the
entire report and all 3,440,640 artifact bytes exactly. Apart
from the artifact metadata, the report is identical to the
checkpoint 79 compact evidence. All 14 earlier scalar matches,
6 scalar and 14 external pair qualifications remain unchanged.

    python -m scripts.check_mna_active_split_observation --trace-file split.f64le > split.json
    python -m scripts.verify_mna_active_split_observation split.json --trace-file split.f64le --prior-impulse active-ordered.json --prior-nonimpulse active-nonimpulse.json --remeasure

Eight focused tests passed, including incomplete/reordered
payload, declared-but-missing artifact, modified reference,
modified native binary32 values and altered complete trace
evidence even with an updated artifact hash. Compact-only
reports remain explicitly supported without the artifact.
No normal scalar output or product path is changed.
