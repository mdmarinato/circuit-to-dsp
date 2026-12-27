# Factory MVP acceptance ledger

The MVP supports a declared envelope, not arbitrary photos or an electrical
equivalence claim. Its score is the number of verified rows below divided by
ten. A partial row contributes zero. Reports from another simulator, scanner,
machine or hardware revision must remain labeled as such.

| # | Gate | Current status | Evidence required to mark verified |
| --- | --- | --- | --- |
| 1 | Traceable test bank | Verified | Source and case identifiers, rights status, input form, known failures and expected outcomes are recorded in the [source bench](source-test-bank.md). |
| 2 | Native intake in supported families | Verified | Exact byte provenance, topology and supported boundaries are demonstrated in the [coverage matrix](factory-coverage.md). |
| 3 | Studio workflow | Verified | Users can open supported examples, compare a signal and inspect/download the result, as in the [three-circuit trial](factory-trial.md). |
| 4 | Native plugin proof | Verified | Selected Linux CLAP/VST3 hosts run exported models with documented supported rates and modes; see the [trial](factory-trial.md). This does not qualify other OSes or DAWs. |
| 5 | Broader active conversion | Verified in RC.3 | The [owned T-feedback amplifier](owned-t-feedback.md#gate-5-qualification) is a previously refused topology. The frozen load, ports and model were validated through actual export and an independent reference. Wrong polarity, unsupported models and a missing branch remain blocked. |
| 6 | Measured signal agreement | Partial | Match the exact physical variant, stimulus, control settings and load; hold back data from fitting, specify frequency/linearity/time-domain error limits before testing. Report untouched devices/controls explicitly. The [exploratory bench](exploratory-source-bench.md) separates DC, simulated signal and physical records. The [measured-data intake](evidence/gate6-measurement-intake-2026-12-24.md) records why the recent external leads are not qualification data. |
| 7 | Document/photo intake | Partial | Admit only explicitly validated profiles, with real paired documents/photos and distinct revision evidence. Report correct pin/net extraction separately from recognition and review. Inaccessible or ambiguous connections must remain unresolved, never exported by inference. The [input matrix](input-matrix.md) documents the limits. |
| 8 | Independent unseen batch | Open | At least 20 eligible independent positive circuits across synth, compressor and effect, 18 of 20 or 90% pass with no netlist edits and at least one passing positive per category, p90 local intake at most 120 s, at least 10 negatives and zero false-ready exports. The pilot below does not meet this size or generality. Signal checks and installed-plugin acceptance are separate rows. |
| 9 | Real DAW acceptance | Open | On Linux, Windows and macOS, run real sessions against the exact installed artifact for every declared profile/format, with transport, controls, bypass where applicable, offline processing and project reopen. See the [DAW acceptance matrix](factory-daw-acceptance.md). |
| 10 | Integrated candidate and distribution | Open | A clean frozen revision must pass required software and native tests and reproduce its package checksums. Release, Latest and production require explicit scoped authorization and separate verification. See [candidate packaging](factory-trial.md#candidate-packaging-gate). |

**Published RC.3: 5/10 (50%)**. The separate older preview branch has the
4/10 record. The [RC.3 pre-release](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.10.0-rc.3)
is the base for continued development, not a replacement for stable.
Its [qualification run](https://github.com/mdmarinato/circuit-to-dsp/actions/runs/51613932748)
built and tested the exact release source. Gate 5 is still limited to the
explicitly qualified T-feedback family and does not extend to hardware.
See the [RC.3 continuation handoff](evidence/rc3-continuation.md).
Gates change only when their evidence is earned.
A negative test that blocks an incorrect export is progress; it is not
positive hardware or automatic-conversion coverage.

## Run the frozen native-text pilot

```sh
python scripts/check_factory_holdout.py holdout-frozen/manifest.json
```

An independent case author froze input bytes, expected profiles, numerical
targets and negatives before running the product. The runner actually posts
the bytes to local Circuit2DSP, checks input and artifact hashes, validates
generated C99 syntax, and verifies that the direct convert endpoint cannot
export matched negatives. It does not modify the files, save any audio
payloads, install a plugin or open a DAW.

The pilot covers four authored, held-out cases within documented native-text
families (synth, compressor, leveler, and drive) and four matched unsupported
variants. These cases are not independently sourced new instrument designs.
An expanded corpus must be frozen and reviewed externally before anyone may
use the full gate flags. Do not increase its denominator by counting changed
parameters, duplicate encodings or image transformations as independent
designs. Use `--require-full-gate` for a qualification run; the bundled pilot
must not pass that stricter gate. Inspect `positive_by_kind` in the report:
a passing aggregate cannot compensate for zero successes in any category.
The `qualifying_cohort` counts, pass rate and p90 consider only the declared
synth, compressor and effect profiles. Ancillary cases remain visible in
the pilot totals; they cannot pad the qualifying cohort, and any failed
negative still blocks the full gate. A refusal carrying exportable Vult
source also fails the negative check. The runner does not verify the
external provenance attestation.

The fixture is replayed through both server mounts. A mounted replay never
adds to the denominator; disagreement fails the case, and latency uses the
slower mount for each input.

## Actual external inputs: first effect stratum

Three previously unreferenced CircuitJS filter files from one upstream source
were frozen in the [analytical manifest](../external-holdout-meta/fx-freeze.json)
before the comparator ran. Their original text bytes went through local graph
intake and Vult export on both mounts. The resulting kernels matched the
independent analytical responses at eight predefined frequencies per input;
see the [observations](../external-holdout-meta/fx-observed.json). These are
three effects from one upstream source, not six independent inputs, and not
evidence for external synth and compressor coverage.

The comparison used a bounded, longer lab impulse for the slow notch. A
separate, shorter Python verification window may initially refuse it;
the successful long lab result does not downgrade the tail threshold or
prove behavior outside the eight comparison points. If this fixture is used
to tune the verifier, it becomes a regression fixture rather than a new
holdout for that verifier. Circuit files and compiled derivatives are not
included.

After adopting the notch as a regression, the local CLI now starts at 8,192
samples and doubles up to 65,536 only as needed. The entire final 256-sample
window must stay below the existing tail tolerance. The [notch CLI rerun](evidence/circuitjs-notch-ac-window-2026-12-23.json)
passed at 16,384 samples over 64 frequencies against ngspice; an authored case
that still rings at the cap remains unverified. This does not change the
Vult export or the direct Studio analyze route.

Ten [pre-frozen refusal candidates](../external-holdout-meta/negative-nominations.json)
were then checked without source edits in 40 local HTTP requests. All ten were
blocked from export. Six KiCad XML inputs returned topology only; their 422
on the direct converter is the XML route contract, not a proof that a
device model was qualified. Four CircuitJS inputs were refused by saved-state
or unsupported-element checks. See the [observed stages](../external-holdout-meta/negative-observed.json).
The positive external cohort is still only three effects, with no qualified
external synth or compressor positives. Gate 8 remains open.

### Two external synth near misses (diagnostics only)

The pre-frozen [inputs](../external-holdout-meta/gate8-freeze.json) are distinct
from the prior cohorts:

- [Dune relaxation example](https://github.com/milkway/dune/blob/4e82d10fc7c3acaf8738d3b4e090d13074745a04/r/vignettes/defaults.Rmd)
  (BSD-3-Clause): the exact embedded SPICE byte span uses a self-sensing
  switch, one resistor, and a switch-model statement outside the supported
  oscillator form.
- [ngspice-rs switch transient conformance deck](https://github.com/michaelnavazhylau/ngspice-rs/blob/b9fc7bdcc91e7081a0c6a942f5dfaf4c2074a629/conformance/netlists/switch_tran.cir)
  (ECL-2.0): the complete deck combines multiple experiments, extra sources,
  and three switch models. The oscillator branch was not extracted.

The [original observations](../external-holdout-meta/gate8-observed.json) were
independently reproduced at preview commit
`41d38f3ddc0f19ee06a423f5c9ea5718115822e1`. Both returned 422 on
`/circuit-graph` and `/convert` under both `/` and `/circuit2vult` (eight
requests, no download). Graph intake reports distinct structural refusals;
the converter emits a generic netlist error for both. This is boundary
evidence, not a synth conversion, DSP comparison, or expansion of the
qualified positive or negative cohorts. Only metadata is included.

### Independent parameterized switch boundary

The whole [Kronspice example](https://github.com/fdamador/kronspice/blob/713b66021dfbca32ce029eff2da0cd6f3b0fc31a/examples/switch_relaxation/relax.cir)
instantiates two parameterized self-sensing relaxation cells. The
[pre-frozen metadata](../external-holdout-meta/kronspice-freeze.json) and
[observations](../external-holdout-meta/kronspice-observed.json) record that
the unchanged deck returned 422 in all four requests at preview
`48b404c57bf1ef63169af4f868c8cf55d0a04350`. On both mounts, graph intake
refused the multi-cell structure and conversion refused export under the
inspection-only contract. No cell was extracted or normalized. This
diagnostic does not add to either qualification cohort; the circuit source
and derivatives are not included.

### Two fresh community intake diagnostics

The [frozen provenance](../external-holdout-meta/community-intake-freeze.json)
and [observations](../external-holdout-meta/community-intake-observed.json) record
two separate source designs at preview `a0b2ce08bab6d1dae9559484dd1939e63c1f6927`:

- [AudioDIWHY LC oscillator](https://github.com/cslammy/discrete-designs/blob/0302de8510f6c35ad8a8e1cd1891c6ddc306af3d/falstad%20LC%20OSC%201.txt)
  (MIT). The original `.txt` is a Falstad `<cir>` XML snapshot with saved
  capacitor and inductor state, not the supported legacy CircuitJS text.
  The original name routes to the text parser, which refuses it. Explicitly
  selecting the CircuitJS route with identical bytes still refuses the
  simulator header; the direct converter returns the CircuitJS route message.
  No state was cleared and no alternate oscillator model was substituted.
- [Hawk453 LM741 low-pass](https://github.com/Hawk453/Active-Low-Pass-Filter-PCB/blob/b59b4e087318499946eb5b6d5dd51af5d12caab6/Second_Order_Low_Pass_Filter_Ac.kicad_sch)
  (GPL-3.0). The unchanged project was exported to XML in KiCad 10.0.8.
  Studio reports 10 components, 11 nets and 26 pin contacts, but blocks
  projection: C1 and C2 are labeled `C`; R1 through R4 are labeled `R`.
  Reading the topology is not model or circuit qualification. The direct
  converter's 422 is its XML route contract, not another electrical test.

All 12 local HTTP requests were run, six per mount. A separate Chromium pass
confirmed the actual import behavior without replacing the open circuit.
There were no exports or raw files added, and no elapsed times from these
diagnostics enter the positive speed gate. Neither candidate nor the
CircuitJS routing control increments the positive or negative cohort.

For the next eligible blind batch, reserve source originals from independent
authors that already contain the accepted format, actual component values,
port/load definitions and model or startup conditions. An upstream export
of a published exact KiCad design is fine; filling values from a README,
altering a saved snapshot or substituting a chip model during qualification
is not. For synth and compressor candidates, first obtain a separately
versioned startup/frequency reference or gain/attack/release reference,
respectively, including permission for local testing and the original
design revision/hash. Freeze originals and independent references before
intake; an author-supplied revision with newly explicit values or models is
a different frozen source, not a manual edit that turns these diagnostics
into passes. Do not use designs that already informed importer or comparator
changes as unseen evidence for that implementation.

### Two published RC input-envelope diagnostics

The [predeclared freeze](../external-holdout-meta/rc-envelope-freeze.json)
and [observations](../external-holdout-meta/rc-envelope-observed.json)
record two author-distinct RC inputs, posted as unchanged `text/plain`
on both local mounts of `6e11b216f6493afe4f3b14e96d87b4a3cd5eaef3`:

- [La tienda de José / Ascurraj](https://shop.ascurrajdev.com/proyectos/filtro-rc-pasa-bajos-0-1e4b61cb93b66262)
  publishes an original 1 kΩ/100 nF RC simulation deck with numeric AC
  reference points. All requests were refused at the human title on
  line 1. The original independent source and later analysis directives
  were not reached or removed. No express reuse license was found.
- [Copperhead Fang](https://github.com/copperheadhq/fang/blob/514a47258ac7980d509a6f45adade1b78d535d2a/examples/rc_filter/out/rc_filter.net)
  publishes a 10 kΩ/10 nF RC with two physical header symbols and an
  [independent published bench record](https://github.com/copperheadhq/fang/blob/514a47258ac7980d509a6f45adade1b78d535d2a/examples/rc_filter/out/verification.txt)
  that reports about 1590 Hz for the connector-free test circuit.
  All requests were refused at the version-E S-expression `.net`
  opener. The repository is Apache-2.0; the source is not included.

A raw KiCad-style S-expression `.net` is not the supported KiCad XML
netlist. An exact original `.kicad_sch` is also an S-expression, but
it can enter the separate local KiCad XML-export path when the original
schematic and libraries are available. It still needs supported values,
models, and explicit input/output/return roles. Converting or
reconstructing these two source files to make them pass was not part
of the diagnostic.

Across eight requests, both graph and conversion routes returned 422
with no download. No Circuit2DSP numeric response was produced, so the
authors' numeric references were not compared to DSP output. These are
exploratory input-format controls only: **zero new qualification
positives, zero new qualification negatives**, and no new speed or
physical evidence. Only URLs, digests and observations are committed.
