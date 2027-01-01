# Circuit2DSP conversion and validation roadmap

[Circuit2DSP](../README.md) · [Documentation](README.md)

The workflow is **upload → convert → listen and download Vult**. Preserve circuit behavior under the same measured conditions. Expose the netlist and the evidence behind the result. Manual review can resolve missing values or connections when there is sufficient information.

## General-purpose conversion

The goal is to accept arbitrary analog, digital, and mixed-signal designs and generate Vult when their behavior can be modeled and verified. File recognition and DSP coverage can expand independently. When a design reaches a modeling limit, preserve its recognized graph and evidence and identify the unsupported part or behavior that blocks export.

Use the same graph and review workflow for user uploads and reference cases. Add support by component model, circuit behavior, or input capability. Keep design-specific models and source matching scoped to their examples. Test each reusable capability on independently drawn circuits before claiming wider support. See [verified coverage](validation.md#verified-coverage) for the current limits.

## Status and next work

The [current cycle](evidence/checkpoints-1199-1298.md) records the verified
release and the unloaded DAC tolerance bound. The [previous cycle](evidence/checkpoints-1099-1198.md)
lists unresolved hardware questions across the source catalog.
The [BMC077 DAC](evidence/bmc077-parallel-dac.md) and
[BMC076 common-input gates](evidence/bmc076-common-input.md) keep their
source conflicts and blocked status. Next, obtain installed-part evidence,
input and output levels under load, and simultaneous transition captures.
For [BMC074](../database/source-revision-audits/bmc074-supply-1194.json),
measure both channels together. The two offset tracks alone shift the
other channel by up to 266 µV from its centered-neighbor reference on the
tested grid. Twelve of 162 signed channel-one demands exceed the filtered
rails for each supply option. Repeat with
`python -m scripts.check_bmc074_supply Documentation.pdf` using the
[pinned build document](https://www.bartonmusicalcircuits.com/attoffinv/Documentation.pdf).
Both wirepad polarities and common sleeve instructions are known.
The assembled contacts, TL074 clipping and actual rail currents remain open.

The [consolidation and prioritized qualification gates](evidence/consolidation-2026-12-30.md)
summarize the current evidence across graph recognition, explicit exports,
software fidelity, Studio, host and release boundaries. The next product
milestone is one complete, independently measured drawing-to-DSP
workflow rather than promotion of any incomplete research population.

The [registered-source utility expansion](source-catalog-scoped-utilities.md) now lists six scoped ideal outputs from four Barton designs, with independent numerical controls and explicit hardware limits. Prioritize complete source revisions, staged jack/control behaviors, and physical captures before promoting any of these references.

The [complete-source graph gate](source-completeness.md) now accounts for all native component contacts on the passive Len Popp reference and blocks scope inflation. Extend this contract to full multi-channel Barton designs, power and control wiring, while keeping unknown BOM conflicts and hardware fidelity unresolved.

The [Parts planner](stock.md) compares nominal values and quantities independently of circuit recognition. The next evaluation needs labeled photos of distinct parts under varied lighting, including unreadable controls. Record wrong suggestions and false positives separately from ambiguous results. A match does not establish physical equivalence.

The [0.9.0 integration PR](https://github.com/mdmarinato/circuit2dsp/pull/84) starts at main `05c34fe` and collects [#78](https://github.com/mdmarinato/circuit2dsp/pull/78) through [#83](https://github.com/mdmarinato/circuit2dsp/pull/83). See the [release archive](../downloads/README.md) for packaged builds. Use the PR for commit history, verification and handoff.

**Goal** — preserve the behavior of a circuit from the drawing to the audio output under stated conditions. An electrical match, a compiled DSP comparison and a physical measurement each need separate evidence. See the [criteria for a 1:1 claim](#criteria-for-a-11-claim).

| Phase | Implemented evidence | Next acceptance tests |
| --- | --- | --- |
| 1. Transcription | [KiCad pins and orientation](kicad-audit.md), [PDF and raster review](recognition.md), selected multi-page designs, handwritten hints, 96 DPI paired labels and [case-level scan comparisons](architecture.md#compare-two-recognition-runs) | Expand KiCad, SPICE, multi-sheet PDFs and photos. Test unfamiliar drafters, pin numbers, junctions, crossed wires and open leads on held-out data. Calibrate confidence and score correction proposals separately from automatic accepts. |
| 2. Circuit engine | [Shared graph](../circuit2dsp/circuit_graph.py), [automatic CLI](build.md#automatic-conversion), [WDF tree and multiport](engine-study.md), [offline coupled diode checks at every node](solver-study.md#offline-coupled-solver) | Select and report the solver from topology, preserve loading and probe direction, verify split pairs and rigid sections, extend coupled solves to circuits without a passive DC return. Verify compiled kernels against the offline node checks. |
| 3. Devices | [Static silicon, germanium, Schottky and LED models](../circuit2dsp/diodes.py), two-shunt coupling, matched NPN base current and emitter resistors, [finite op-amp gain and bandwidth](../circuit2dsp/opamp.py) | Add clipping rails and slew rate, temperature and supply sweeps, transistor bias, PNP, JFET and MOSFET. Require device curves and independent tests for tubes, transformers, OTA, VCA, optocouplers, PT2399 and BBD clocks. Keep unsupported devices visible. |
| 4. Fidelity | [Vult, WDF, ngspice and oversampling](engine-study.md), [symbolic checks](symbolic.md), [transient gates](validation.md#reactive-diode-comparison) and [PCM analysis](../scripts/check_audio_capture.py) | Compare gain, phase, burst, release, THD, IMD, aliases and noise across levels. Exercise adaptive rate selection and seeded component tolerance runs. Calibrate a physical loopback and measure reference units. |
| 5. Studio | [Pin editor](recognition.md#edit-a-drawing), live voltage probes, [circuit A/B, input monitoring, recording and MIDI](controls.md#play-music), standalone AUX | Add current probes, engine A/B, null listening, optional latency and gain alignment with raw values preserved, automation recording and deadline diagnostics. Test physical interfaces and device changes. |
| 6. Export | [Vult, C++17, reports](engine-study.md), [local VST3, CLAP and LADSPA](plugins.md), AudioWorklet playback | Verify portable WebAssembly and worklets, SPICE and KiCad round trips, Faust feasibility, embedded and standalone targets. Test individual DAWs, channels, state and automation. |
| 7. Monotron | [Component and probe coverage](references.md#monotron-scope), control and supply evidence, feedback and delay approximations | Resolve power and control contacts, reconstruct VCO/LFO around F1/F2, sweep filter and feedback, characterize the PT2399 clock. Verify AUX and headphones with a calibrated physical unit. |
| 8. Infrastructure | [Parallel audits](testing.md), [pinned deployment with rollback](deployment.md#update-an-existing-vps), [release archive](../downloads/README.md) | Keep heavy builds offline. Measure VPS memory, bound caches by size and invalidate by reference, model and tool versions. Run release checks, preserve checksums and leave a reproducible PR handoff for every advance. |

### Experimental linear reference

The [internal-rate and nominal-frequency study](evidence/nominal-rate-fidelity-2026-12-31.md)
compares 40 physical voltage observations at four internal rates with
ordinary and single-anchor mappings; all 12 compiled spots qualify
against discrete theory, while nominal broadband accuracy remains a
separate rate/resampling question. The [causal base-rate diagnostic](evidence/oversampled-host-fidelity-2026-12-31.md)
measures all 64 actual compiled interpolation/decimation paths and
three state witnesses, preserving delay and raw traces. Polyphase
resource efficiency and native/host gates remain separate. A
[streaming polyphase diagnostic](evidence/polyphase-host-fidelity-2026-12-31.md)
preserves all 48 direct-host trace identities, reduces the structural
FIR multiplication count by the factor and retains causal delay,
image/alias and block-state controls. The [native binary32 follow-up](evidence/native-polyphase-host-2026-12-31.md)
measures all 15 selections and retains 10 native refusals; final
representation floors are below the absolute limit, requiring
separate arithmetic attribution before any product admission. The [FIR precision attribution](evidence/native-host-precision-attribution-2026-12-31.md)
replays all fifteen native observations; widened FIR accumulation
recovers one case while nine refusals remain, with separate
actual-kernel-only projections. The [physical-state precision study](evidence/native-physical-state-precision-2026-12-31.md)
compares compensated and ordered two-word native scalar kernels:
13/15 each qualify, and the ordered form recovers all waveform
checks while two inductor frequency refusals remain. The [spectral attribution](evidence/native-inductor-spectral-attribution-2026-12-31.md)
replays eight exact traces and finds that independently rounding the
JS inductor output to binary32 alone misses the low-frequency
relative gate, motivating a separately measured quantization-feedback
experiment rather than a relaxed threshold. The [native residual-feedback study](evidence/native-quantization-feedback-2026-12-31.md)
reproduces all 15 baselines and measures 60 alternatives; only the
joint input, kernel and output realization recovers both remaining
frequency refusals without a regression (15/15 implementation,
8/15 separate nominal target). Native spectral/image and plugin
qualification remain open. The [preregistered spectral and sustained-signal checks](evidence/native-spectral-dynamics-preregister-2026-12-31.md)
separate isolated native stages from actual kernel multitone probes. The
[measured follow-up](evidence/native-spectral-dynamics-2026-12-31.md)
passes 33/33 images, 13/13 aliases, three wire probes and all 30
sustained native multitone attempts. A
[diagnostic plugin wrapper contract](evidence/native-plugin-wrapper-preregister-2026-12-31.md)
freezes native CLAP/VST3 rate, latency, block/reset and channel probes.
The [raw ABI diagnostic measurements](evidence/native-diagnostic-plugin-abi-2026-12-31.md)
pass all 228 fixed attempts (114 per format), including measured
latency, byte-exact bypass, independent stereo and reset controls;
actual DAW verification and any product admission remain open. The
[preregistered callback resource probe](evidence/native-plugin-callback-resources-preregister-2026-12-31.md)
checks bounded allocator interposition and caller floating-point
control preservation separately from short timing measurements.
The [measured resource probe](evidence/native-plugin-callback-resources-2026-12-31.md)
replays all 228 ABI attempts, reports zero observed exported allocator
calls and zero caller-control changes over 468,816 process and five
explicit CLAP reset callbacks; all fresh binary receipts and output
traces match the prior evidence. A
[preregistered adaptive nominal-rate study](evidence/native-adaptive-rate-preregister-2026-12-31.md)
freezes all 40 physical observations and prospectively chooses one
common causal rate/mapping per deck before actual native validation.
The [measured common-rate cohort](evidence/native-adaptive-rate-2026-12-31.md)
retains 40/40 native waveform, implementation and nominal passes,
15/15 conservation checks, but only 36/40 full qualifications:
four independent compiled-JS agreement refusals remain. The
[preregistered high-precision attribution](evidence/native-js-roundoff-attribution-preregister-2026-12-31.md)
separates rounded coefficient and recurrence error from candidate
error on all four refusals and matched positive controls. In the
[measured attribution](evidence/native-js-roundoff-attribution-2026-12-31.md)
the independent Decimal reference localizes the discrepancy to
the original direct-form compiled JS recurrence, while the original
refusals and threshold remain intact. A
[preregistered independent stable reference](evidence/native-independent-reference-preregister-2026-12-31.md)
uses implicit physical-state equations and Decimal cross-checks
for all 40 frozen observations without erasing original outcomes.
The [measured stable reference](evidence/native-independent-reference-2026-12-31.md)
reproduces the original 36/40 result and independently qualifies
40/40 under the alternative diagnostic contract, including raw
conservation and resistance/omission negatives; no product admission.
The [preregistered shared observation study](evidence/native-shared-observations-preregister-2026-12-31.md)
freezes one tuple-returning physical state and shared interpolation
while retaining exact independent observation/residual/decimator
behavior across all 40 outputs. The [measured shared realization](evidence/native-shared-observations-2026-12-31.md)
reproduces all 160 candidate JS/native traces exactly and
reduces the summed structural FIR count by 32.14%, while
retaining the 36/40 original and 40/40 alternative statuses. The
[preregistered shared raw ABI test](evidence/native-shared-abi-preregister-2026-12-31.md)
freezes mono-input fan-out to two or three ordered physical
observations, with explicit unsupported-rate bypass and guarded
callback compatibility checks. The [measured fan-out ABI](evidence/native-shared-abi-2026-12-31.md)
passes 84/84 actual CLAP/VST3 attempts and the exact previous
228-row compatibility replay, with zero observed exported
allocator calls or caller MXCSR changes in the bounded guard. The
[preregistered out-of-sample holdout](evidence/native-adaptive-holdout-preregister-2026-12-31.md)
freezes 13 new decks and 35 outputs covering rate-selection and
slow-tail/high-Q edge cases before compiling any selected pair.
The [measured holdout](evidence/native-adaptive-holdout-2026-12-31.md)
retains all 35 outputs: 30 measured, five original pole-margin
blocks, 25 alternative per-output qualifications, with slow-tail
and high-resonance inductor frequency refusals retained. The
[preregistered holdout tail and pole-feasibility audit](evidence/native-holdout-tail-preregister-2026-12-31.md)
keeps the original guard and tests separate longer zero-extension
impulses without promoting the original refusals. The [measured tail audit](evidence/native-holdout-tail-2026-12-31.md)
finds no feasible common pair for either originally blocked deck,
replays all 24 old prefix hashes, and settles every extended tail,
while retaining the moderate capacitor relative-frequency refusal.
The [preregistered spectral residual study](evidence/native-holdout-spectral-attribution-preregister-2026-12-31.md)
freezes the three remaining relative-frequency refusals and four
matched passing controls to isolate the actual input/kernel/FIR/output
rounding layers without changing the pass gate. The [measured residual attribution](evidence/native-holdout-spectral-attribution-2026-12-31.md)
replays all original raw hashes and quantizers, and localizes the
three remaining refusals to dominant final-rounding residuals;
the captured pre-output responses all pass the relative gate. The
[preregistered output residual-filter comparison](evidence/native-holdout-output-feedback-preregister-2026-12-31.md)
freezes eight actual native output quantizers on seven observations
without changing any upstream arithmetic or numerical limits. The
[measured comparison](evidence/native-holdout-output-feedback-2026-12-31.md)
recovers the low moderate capacitor using Nyq1 without losing a matched
control, but neither inductor is recovered by any variant. Isolate the
scalar decimal transport from the emitted binary32 bits before
interpreting the remaining relative-frequency error. The
[preregistered actual scalar-bit comparison](evidence/native-holdout-bits-preregister-2026-12-31.md)
retains all prior dispositions and separates these two residuals.
The [measured bit attribution](evidence/native-holdout-bits-2026-12-31.md)
recovers both baseline high-resonance inductors with exact scalar
bits; the historical decimal transport dominated their apparent gain
error. The capacitor still needs a different output filter. The
[preregistered wider exact-bit policy](evidence/native-bits-policy-preregister-2026-12-31.md)
freezes baseline and Nyq1-for-C strategies on 75 existing observations
(including the five unchanged physical guard blocks). The
[measured wider exact-bit policy](evidence/native-bits-policy-2026-12-31.md)
retains all 40 development and 27/35 holdout original-horizon passes;
all six separately extended impulses pass under the policy. No previous
short-horizon or pole-guard refusal is overwritten. The
[preregistered shared exact-bit policy](evidence/native-shared-bits-policy-preregister-2026-12-31.md)
requires exact scalar-equivalent shared tuple traces on the same
measured decks and unchanged refusals. The
[measured shared exact-bit policy](evidence/native-shared-bits-policy-2026-12-31.md)
reproduces all 292 scalar lane/stimulus witnesses, preserves every
scalar disposition and cuts structural FIR work by 32.46% in this
frame-weighted workload. The [preregistered raw ABI policy](evidence/native-shared-bits-abi-preregister-2026-12-31.md)
freezes actual CLAP/VST3 callback checks for three diagnostic fan-out
modules, preserving original and extended dispositions. The
[measured raw ABI policy](evidence/native-shared-bits-abi-2026-12-31.md)
passes all 132 ABI/bit/resource rows and 126 numeric rows, retaining
the six original short-horizon refusals and separate extended passes.
The [second preregistered independent holdout](evidence/native-guard-horizon-holdout-preregister-2026-12-31.md)
freezes new component values, guard-aware common selection and a
bounded prospective modal-decay horizon without weakening gates. The
[frozen prediction plan](evidence/native-guard-horizon-holdout-plan-2026-12-31.md)
selects 11/13 feasible decks and two 16384-frame horizons. Both
physical-guard refused decks remain uncompiled. The
[measured second holdout](evidence/native-guard-horizon-holdout-2026-12-31.md)
passes all 30 feasible observations at the frozen selected horizon,
including five separate extensions, without changing old short
horizon or physical guard decisions. The
[preregistered shared sustained study](evidence/native-second-holdout-shared-preregister-2026-12-31.md)
freezes all eleven feasible new decks and two synthetic amplitude
stresses with exact scalar/shared identity and unchanged gates. The
[measured shared sustained study](evidence/native-second-holdout-shared-2026-12-31.md)
reproduces all 250 lane/stimulus witnesses and preserves prior
short/selected dispositions, but refuses two new full-amplitude
waveforms under the unchanged absolute limit. The
[preregistered sustained peak attribution](evidence/native-sustained-peak-attribution-preregister-2026-12-31.md)
separates exact emitted scalar rounding from upstream error and
checks feasible binary32 codes without changing the limits. The
[measured peak attribution](evidence/native-sustained-peak-attribution-2026-12-31.md)
finds a feasible pointwise binary32 code on every captured sample,
but unconditional nearest rounding fails inductor coherence. The
[preregistered constrained feedback comparison](evidence/native-bounded-output-feedback-preregister-2026-12-31.md)
freezes six causal bounded-state candidates on two targets and
twelve controls at unchanged qualification limits. The
[measured constrained feedback comparison](evidence/native-bounded-output-feedback-2026-12-31.md)
recovers both targets under all three bounded carry modes while
resetting debt introduces an inductor coherence refusal. The
[preregistered wider bounded replay](evidence/native-bounded-wider-preregister-2026-12-31.md)
freezes 70 nV carry on the complete second independent cohort,
with every original, extended and sustained gate preserved. The
[measured wider bounded replay](evidence/native-bounded-wider-2026-12-31.md)
recovers both new sustained refusals across the complete known
cohort: 60/60 sustained lane/stimuli, all selected/extended gates
preserved, no original-horizon or physical-guard promotion. The
[preregistered new amplitude sweep](evidence/native-bounded-amplitude-sweep-preregister-2026-12-31.md)
freezes six genuinely new synthetic amplitudes and distinguishes
cap impossibility from external waveform representability. The
[measured new amplitude sweep](evidence/native-bounded-amplitude-sweep-2026-12-31.md)
passes all four decks at the sampled amplitudes through 1.0,
with explicit higher-amplitude binary32 impossibility and
independent-reference precision refusals retained. The
[preregistered binary64 output diagnostic](evidence/native-binary64-output-preregister-2026-12-31.md)
freezes actual raw 64-bit return on the same upstream path and
keeps historical binary32 outcomes separately. The
[measured raw binary64 return](evidence/native-binary64-output-2026-12-31.md)
recovers all four high-amplitude binary32 waveform refusals while
retaining both separate independent-reference precision refusals. The
[preregistered shared raw binary64 and capability audit](evidence/native-shared-binary64-preregister-2026-12-31.md)
requires exact scalar/shared raw return and actual supported
precision negotiation from existing owned modules. The
[measured shared binary64 and capability audit](evidence/native-shared-binary64-2026-12-31.md)
replays all 91 scalar/shared returns exactly; all six existing
DPF diagnostic binaries lack advertised 64-bit support.
A [local plugin matrix](evidence/local-native-plugin-matrix-2026-12-31.md)
rebuilds the existing supported profiles under DPF and Pedalboard;
it does not qualify the experimental multirate kernel or a DAW.

The [R/C/V/G MNA checkpoint](evidence/experimental-linear-mna-2026-12-30.md)
fixes independent voltage-source constraints and verifies an authored
differential transconductance fixture against closed-form and ngspice
responses. This is an offline prototype check, not an OTA device model
or a new supported automatic export profile. The [controlled-source
checkpoint](evidence/experimental-mna-controlled-2026-12-30.md) adds
independent current and differential voltage-controlled voltage stamps,
with separate source-column and branch-current ordering checks. The
[one-state kernel checkpoint](evidence/experimental-mna-kernel-2026-12-30.md)
eliminates algebraic variables for a deliberately bounded topology and
compares actual compiled Vult JavaScript and C++ with independent references.
The [coupled two-state checkpoint](evidence/experimental-mna-two-state-2026-12-30.md)
adds two independent grounded states, internal probe comparisons and a
target-rounding stability gate; the capacitor-swap control demonstrates
why checking only the output can miss an internal error. The
[negative-feedback export cross-check](evidence/experimental-mna-feedback-export-2026-12-30.md)
verifies the existing finite-amplifier CLI against an independent
MNA realization for a follower and a loaded inverting stage.
The [oriented floating-state checkpoint](evidence/experimental-mna-floating-states-2026-12-30.md)
retains original capacitor branch voltages, detects redundant states
and cross-checks two existing passive CLI profiles. An [opt-in
offline cross-audit](evidence/experimental-mna-cross-audit-2026-12-30.md)
checks bounded R/C text graphs, all internal and capacitor probes,
and the existing checked product output without changing conversion. The
[frozen example corpus](evidence/experimental-mna-example-corpus-2026-12-30.md)
records all 17 source identities, four eligible cases and 13 explicit
exclusions; it requires complete probe coverage before passing. An
[opt-in checked CLI receipt](evidence/experimental-mna-cli-receipt-2026-12-30.md)
now requires that audit before publication when explicitly requested,
without replacing the existing export gate or changing the default source.
An [experimental inductor-current reduction](evidence/experimental-mna-inductor-states-2026-12-30.md)
retains oriented ideal L current states and cross-checks five existing
RL/RLC examples. The opt-in gate remains R/C-only pending separate
mixed-state corpus qualification. The [separate R/L/C offline audit](evidence/experimental-mna-rlc-audit-2026-12-30.md)
checks directly measured native ngspice inductor-current probes on
five examples; a current-only mutation fails despite a correct output.
The [frozen inductive corpus](evidence/experimental-mna-rlc-corpus-2026-12-30.md)
requires five eligible examples and all 18 probes, with separate A/V
current units and original terminal orientation. The [explicit inductive CLI
receipt](evidence/experimental-mna-rlc-cli-receipt-2026-12-30.md)
adds a separate opt-in publication gate for those bounded R/L/C text
graphs while retaining the original R/C and default export paths.
The optional [native float32 corpus cross-audit](evidence/experimental-mna-native-corpus-2026-12-30.md)
checks all 30 experimental probes and identifies two existing RLC
product realizations that miss the stricter sample-level criterion;
that qualification remains incomplete. The [series-RLC precision
attribution](evidence/experimental-mna-second-order-precision-2026-12-30.md)
reproduces the emitted native arithmetic, separates coefficient and
operation rounding, and qualifies a separate MNA candidate without
changing or weakening the default product. A [separate explicit candidate
CLI export](evidence/experimental-mna-series-candidate-cli-2026-12-30.md)
now requires both original and alternate product gates, waveform
equivalence and the strict native cross-audit before publishing that
series RLC MNA source. The [varied non-impulse qualification](evidence/experimental-mna-series-variant-qualification-2026-12-30.md)
checks 15 value/order pairs with seeded noise and step input; two
miss the stricter native waveform limit in the initial realization.
[Balanced LC coordinates and an additional publication gate](evidence/experimental-mna-lc-balance-2026-12-30.md)
resolve those two failures across the unchanged population/limits and
require the non-impulse check for explicitly requested candidates.
The [complex-frequency MNA witness](evidence/mna-frequency-witness-2026-12-30.md)
records typed complex points and reconciles exact probe/source
identities and existing pointwise limits before opt-in publication.
The [MNA bundle verifier](evidence/mna-bundle-verifier-2026-12-30.md)
reconciles the complete RC/RLC/candidate receipt and optional
local remeasurement; it does not authenticate prior execution.
A [bounded text preflight and full CLI population replay](evidence/mna-cli-boundary-corpus-2026-12-30.md)
checks all 51 explicit profile/example selections and refuses
nontext or oversized opted-in inputs before recognition.
The [waveform peak-pair witnesses](evidence/mna-waveform-witness-2026-12-30.md)
link the deterministic impulse and nonimpulse sample identities,
reconcile recorded peak pairs and enforce the unchanged limits;
full trace remeasurement remains a separate check.
The [independent complex-probe conservation study](evidence/mna-conservation-2026-12-30.md)
checks Kirchhoff and branch relations across all 12 prior eligible
CLI selections and detects consistently flipped current/voltage
points even when individual error summaries still match.
The follow-up requires this graph coherence gate before opt-in
publication and re-derives the recorded report during local receipt
verification and optional remeasurement.
The [exact ideal-feedback MNA constraint](evidence/experimental-mna-ideal-feedback-2026-12-30.md)
adds a separate voltage-nullator/output-current abstraction and
qualifies the nominal Sallen-Key example without changing CLI scope.
The [varied ideal Sallen-Key study](evidence/experimental-mna-sallen-key-qualification-2026-12-30.md)
finds one of five cases meets the full product/candidate native gate;
four candidate non-impulse checks pass but the slow corner remains unqualified.
The [compensated delta-state precision study](evidence/experimental-mna-sallen-compensated-2026-12-30.md)
qualifies five independent candidates and all 25 non-impulse probes,
while isolating the remaining original-product decimal coefficient
error; original JS equivalence remains incomplete (4/5).
An [independent observable-coordinate Sallen-Key recurrence](evidence/experimental-sallen-observable-2026-12-30.md)
avoids that coefficient cancellation in a separate graph-derived
source, but preserves the failed original-equivalence gate and
leaves ordinary export unchanged.
A [preregistered long-duration migration study](evidence/sallen-product-migration-2026-12-30.md)
retains 18 value/order cases and three negative controls; near-Nyquist
float32 failures leave the prospective migration at 15/18 without
changing the ordinary export.
The [signed complementary recurrence](evidence/sallen-signed-migration-2026-12-30.md)
recovers all 18 prior cases but passes only 6/10 prospective
holdouts, identifying the remaining high-Q native limitation.
The [explicit signed correction CLI](evidence/sallen-signed-cli-2026-12-30.md)
prevents unqualified publication per input, while retaining the
ordinary source and every existing MNA gate.
A [high-Q two-word comparison](evidence/sallen-two-word-2026-12-30.md)
recovers the four signed falsifiers with different explicit
forms, but neither form qualifies the full high-Q population;
no alternative is silently substituted.
The [ordered two-word follow-up](evidence/sallen-ordered-pair-2026-12-30.md)
recovers all 15 previous failures with explicit binary operation boundaries:
28/28 attempts pass the unchanged research gates. Existing CLI sources remain unchanged.
A [new prospective ordered holdout](evidence/sallen-ordered-holdout-2026-12-30.md)
adds 20/20 eligible passes and four original guarded attempts,
including signed-transition and asymmetric-resistance cases.
A [tail diagnostic](evidence/sallen-tail-diagnostic-2026-12-30.md)
confirms the two extreme original refusals against independent long
reference traces; the existing measurable-tail limit is preserved.
A [research report verifier](evidence/sallen-ordered-study-receipt-2026-12-30.md)
binds both ordered populations, sources, gates and controls; it does
not replace the existing product receipt verifier.
An [experimental voltage-branch current probe](evidence/experimental-mna-voltage-branch-current-2026-12-30.md)
recovers independent and controlled algebraic branch currents
with oriented metadata and direct ngspice comparison; a wider
active-current native qualification remains incomplete.
The [active-current conservation study](evidence/mna-active-conservation-2026-12-30.md)
retains six authored fixtures, classifies the blocked algebraic
case and separates native binary32 representability floors
from arithmetic errors. No active CLI expansion.
The [equilibrated active study](evidence/mna-equilibrated-active-2026-12-30.md)
recovered the blocked inverting holdout with an explicit scaled solve
and original-equation residual check: all 52 JS probes qualified,
but only two of six cases passed every native criterion.
The [active receipt verifier](evidence/mna-active-witness-2026-12-30.md)
reconciles the same denominator and independently checks the nearest
binary32 witnesses, keeping incomplete receipt evidence incomplete.
The [two-word state candidate](evidence/mna-active-two-word-2026-12-30.md)
improved native conservation to five of six cases, but recovered no
individual native refusals; compiler expression ordering needs review.
The separate [ordered pair candidate](evidence/mna-active-ordered-pair-2026-12-30.md)
retains binary operation boundaries and recovers the three representable
refusals: 47/52 native probes, all six conservation checks. Five scalar
output floors remain too large; no active product scope expansion.
A [nonimpulse full-MNA reference](evidence/mna-active-nonimpulse-2026-12-30.md)
checks the same six cases on dyadic step and seeded noise: 52/52 JS and
49/52 native probes pass; three raw voltage floors remain above the gate.
The [ordered active receipt verifiers](evidence/mna-active-ordered-receipts-2026-12-30.md)
reconcile the ordered impulse and nonimpulse witnesses with optional
full remeasurement while preserving incomplete qualification. A [split-observation diagnostic](evidence/mna-active-split-observation-2026-12-30.md)
reconstructs the two existing native observation words externally and
qualifies 14/14 diagnostic observations, including the eight unchanged
scalar refusals, without altering any scalar source or product gate.
A [continuous amplitude-strata study](evidence/mna-active-amplitude-2026-12-30.md)
measures 156 ordered observations: 52/52, 49/52 and 46/52 native
at three levels, with all nine refusals at the scalar binary32 floor.
The [ordered series RLC study](evidence/mna-ordered-series-2026-12-30.md)
checks 45 mixed-unit observations across fifteen frozen cases:
all pass and 44 ordered native maxima reach the scalar floor,
with the weak-damping guard unchanged.
A [prospective ordered RLC boundary study](evidence/mna-ordered-series-holdout-2026-12-30.md)
retains 30 new observations; native improves from 16/30 to 24/30,
but longer-lived states fail the unchanged nonimpulse terminal gate.
A [series RLC research receipt verifier](evidence/mna-ordered-series-receipts-2026-12-30.md)
reconstructs the independent impedance reference, source identities,
mixed-unit witnesses and both fixed denominators without promoting refusals.
A [longer RLC tail diagnostic](evidence/mna-ordered-series-tail-2026-12-30.md)
reuses the four incomplete cases, preserving the original 4096-sample
study while showing 12/12 ordered passes with appended silence.
An [ordered two-capacitor RC study](evidence/mna-ordered-rc-2026-12-30.md)
recovers two native impulse failures (30/30), with independent
ngspice and all-node conservation; slower nonimpulse cases retain
the unchanged terminal gate.
A [longer passive RC terminal diagnostic](evidence/mna-ordered-rc-tail-2026-12-30.md)
reproduces the original refused and complete controls, verifies all 80
original trace prefixes, and measures 20/20 ordered JS/native passes
with appended silence without promoting the shorter qualification.
An [independent passive modal tail estimate](evidence/mna-passive-tail-envelope-2026-12-30.md)
reconstructs the finite decay of 40 RC/RLC observations from the
physical poles and first two zero-tail reference samples; the
quiet-window estimates are diagnostic, not capture-gate changes.
A [prospective modal holdout](evidence/mna-passive-tail-holdout-2026-12-30.md)
measures 27 of 30 intended observations, retains the original
weak-damping guard and explicitly flags 14 estimates beyond
the finite observed reference capture.
A [reference-only guarded RLC study](evidence/mna-guarded-rlc-reference-2026-12-30.md)
checks the original CLI refusals and 6/6 physical-unit observations
against a 524288-sample independent Decimal reference, without
qualifying or exporting the guarded circuit.
A [temporal graph conservation study](evidence/mna-time-conservation-2026-12-30.md)
checks all paired trapezoidal branch relations across six passive RC/RLC
fixtures, detects twelve polarity controls, and verifies all 90 recorded
full sample traces without overriding individual tail refusals.
An [active full-sample temporal conservation study](evidence/mna-active-time-conservation-2026-12-30.md)
extends the separate diagnostic to E/O source relations and 52
original scalar observations, retaining 49/52 native waveform
qualification despite all six graph-coherence checks passing.
The [signed correction bundle verifier](evidence/sallen-signed-receipt-integrity-2026-12-30.md)
checks exact input/source/netlist and receipt identities, with an
optional independent local software remeasurement; no authenticity
or hardware validation is implied.
A [separately selected two-word CLI correction](evidence/sallen-two-word-cli-2026-12-30.md)
checks exact Q>1 per input, the requested form, and independent
software gates before publishing; a distinct form-bound receipt
prevents silent fallback or conflation with the signed option.

### Research-informed qualification

These experiments refine the phases above. They do not change the
[factory acceptance gates](factory-mvp.md), widen an import profile, or
qualify a release. Freeze each input, independent reference, target, and
falsifier before testing. Treat the numbers below as proposed pilot criteria,
not results. Keep new tools outside the Studio runtime unless a later
decision establishes a benefit, acceptable cost, and compatible rights.

#### First experiments

| Related phase | Experiment | Evidence required |
| --- | --- | --- |
| 4, 6. Fidelity and export | Read the actual emitted coefficient bits and state precision for one resonant biquad. Start with a near-unit-pole RLC case and check the compiled native and browser paths before output clipping or bypass. Use [Gappa's rounding model](https://gappa.gitlabpages.inria.fr/gappa/) only if a numerical check leaves a proof gap. | Positive stability margin at every claimed precision, a decaying zero-input tail, and a coefficient mutation that fails. Record coefficient bits, compiler/backend, FMA and subnormal behavior. The near-unit-pole case is a hypothesis, not a confirmed exporter defect. |
| 1. Transcription | Compare [KiCad PDF Viewer](https://gitlab.com/damped/kicad-pdf-viewer/-/blob/bcc2774af0bf5236fa1ba7ead9fdc36bb5be8c6c/crates/kicad-pdf/src/index.rs) with the existing reader and same-revision KiCad XML. Use 12 matched PDF/XML designs, including at least four hierarchical designs with repeated references, and eight negatives. | Compare exact sheet path, reference, field, and hotspot. Require unique identities and zero false-ready outcomes; look for a 20 percentage-point hotspot coverage gain on unresolved cases. Report p90 time per page separately. A hotspot or a component label never establishes a pin connection. |
| 3. Devices | Preserve external D/S and internal D′/S′ in an authored MOS fixture with asymmetric nonzero series resistance and explicitly attached gate charge. Use [Xyce MOS1](https://github.com/Xyce/Xyce/blob/0fc3a22783e3be1f046901f40203b7b89032fa17/src/DeviceModelPKG/OpenModels/N_DEV_MOSFET1.C#L1412-L1427) as an external reference, not code to embed. | Compare both node pairs, terminal currents and charge at two timesteps. Aim for at most 2 mV on the chosen voltage traces; show at least 10× error for a misplaced gate capacitor or swapped series resistance. Check collapse at zero resistance. This is a step beyond the [ideal overlap fixture](ideal-cmos-gate-drain-overlap.md), not CD4049 qualification. |
| 6. Export | [CLAP validator protocol audit](evidence/clap-validator-protocol-2026-12-31.md): 64/88 successes, 23 optional skips, one reproduced validator crash on parameterless profiles; positive/negative metadata controls and compiled-C99 receipts verified. | Full official validator qualification remains incomplete; resolve the validator issue without mutating the supported parameter schema. No DAW or fidelity inference. |

#### Follow-up experiments

| Related phase | Experiment | Evidence required |
| --- | --- | --- |
| 2. Circuit engine | Use [SUNDIALS IDA](https://github.com/LLNL/sundials/blob/8e17876d3b4d682b4098684b07a85b005a122f81/examples/ida/serial/idaRoberts_dns.c) as a separate offline oracle for a hand-stamped floating nonlinear bridge, not as the realtime solver. | Check internal voltages, KCL, refinement, and consistent initial conditions against the existing limits for the matched profile. An inconsistent initial condition and a reversed differential load must not pass. Consider sparse factoring only after measuring scale, fill and conditioning. |
| 4, 7. Fidelity and hardware | Compare authorized mixed logic/voltage captures on a shared clock. Use the [sigrok VCD format](https://sigrok.org/wiki/File_format:Vcd) as a data reference, without embedding its writer or claiming calibrated samples from format alone. | Recover exact ticks in two authored traces and detect a ±1-tick control. Before interpreting board data, record revision, supply, load, trigger, calibration and uncertainty; report missing/extra edges and p50/p95 delay. Hardware claims remain held if uncertainty is too large or undocumented. |
| 5. Review | Evaluate a revision overlay using [KiRI's approach](https://github.com/leoheck/kiri/tree/21ff94c454d60d24b8a7561aafe64975eb57c8bb), alongside the existing semantic comparison. | On eight revision pairs, distinguish cosmetic edits from electrical changes 8/8. Seek 25% lower median review time without changing any pin-to-net or export decision. |

#### Longer-term studies

- **Alternating-clock BBD:** start with an authored numerical transport test,
  using [Holters and Parker's event-based approach](https://www.dafx.de/paper-archive/details/KbFTgvcTMmHQ2bHZvOUekw).
  With 8–32 stages, sweep, stop and resume the clock. Require no missing or
  duplicated transfers, identical block splits, bounded events per sample,
  and position error at most 0.1 host sample against independent timestamps.
  Keep reconstruction filtering and device fidelity separate. This is not a
  PT2399 model or a hardware claim.
- **State recovery after reduction:** use an independently authored equation
  set, with [ModelingToolkit's index-reduction example](https://github.com/SciML/ModelingToolkit.jl/blob/8679df59bda5debab77342d76f1011aee679f976/docs/src/examples/modelingtoolkitize_index_reduction.md)
  as an offline comparator. Recover the eliminated voltage, current and initial
  capacitor charge against MNA; an open return or short must change the result.
  Do not add a Julia dependency to Studio.

Do not add hosted OCR, replace the solver or Vult, or adopt an agent
orchestration layer for these experiments. Do not admit native model binaries
from uploads. A future offline device-model study must pin the simulator,
compiler, ABI, model bytes, and license before loading anything. Keep the
complete test population distinct from smoke subsets, and report a missing
measurement as not evaluated rather than passed.

### How to resume

1. Fetch main, check open PRs and review the current branch before editing. Keep unrelated local changes intact.
2. Follow [local setup](build.md). On a development machine run `make -j3 verify`. For a focused change run the relevant [audit targets](../Makefile) first. Keep generated reports and private uploads outside Git.
3. Pick one failure or unsupported family, preserve the original graph and add a deliberately broken control. Record measured results and outstanding limits in the integration PR before moving on. Publish and deploy separately.

### Previous milestones

[Release 0.7.0](../downloads/v0.7.0/README.md) brings the recognition, modeling and performance changes together. The original source and its proposed graph stay available after corrections.

[Release 0.6.0](../downloads/v0.6.0/README.md) connects reviewed AC circuits to [music playback and recording](controls.md#play-music). It adds [native Linux builds](plugins.md), split-wire crossing checks, more handwriting formats and a [17-probe Monotron](references.md#monotron-scope) with 58 schematic values.

| Area | Available | Remaining work |
| --- | --- | --- |
| Handwriting and wires | Guarded digit splitting, unit checks, rotated resistor bodies, split crossings and IC outlines | Resolve more handwritten values and marks. Check actual pin numbers and disconnected wires on unfamiliar drawings. |
| Analog models | Fixed RC networks around one diode pair, generic germanium model, adjustable NPN pair and IC4A feedback | Extend verified device models to multiple independent nonlinear ports, transistor bias networks and real IC limits. |
| Monotron | Q11 control, D1/D2, F3, Q12/Q13, PT2399 signal paths and stereo load approximation | Reconstruct the VCO and LFO around F1/F2, power rails, delay clock and chip internals. Device parameters remain estimates. |
| Listening | File and line input, keyboard, MIDI, recording and 2× processing on two nonlinear paths | Check other sample rates, reduce browser scheduling jitter and extend alias reduction to more circuits. |
| Plugins | Local VST3, CLAP and LADSPA builds for Linux | Test individual DAWs, other platforms and multi-channel configurations. |
| Physical comparisons | Paused | Obtain calibrated captures when measurements resume. |

[Release 0.5.0](../downloads/v0.5.0/README.md) adds [handwriting hints](recognition.md#hand-drawn-schematics) and passes [24 original and 36 additional DC rotations](recognition.md#dc-comparison-with-ngspice) with reviewed values and polarities. The [perspective comparison](recognition.md#perspective-comparison) covers 48 projected views and a separate open-wire control. The [AC review in Studio and the CLI](recognition.md#review-an-ac-network) checks every internal wire against ngspice and verifies compiled Vult for the selected output. That release of the [Monotron model](references.md#monotron-scope) used 50 schematic values and exposed 15 probes, including both transistor nodes and the send and wet paths of the delay.

| Development priority | Current work | Remaining limits |
| --- | --- | --- |
| 1. Expand public drawings | [Index 1,014 images](recognition.md#public-handwriting-collection) and 5,782 boxes locally. Group likely repeated layouts from box metadata and keep all 812 non-development images outside tuning. | Verify family membership and annotations before using the 769 remaining candidates. Obtain measurements and reference frequencies where available. |
| 2. Read handwriting | Separate a baseline-connected V suffix, check decimal ink and reject unit conflicts with a visible source mark. [Review AC anchors](recognition.md#in-studio) and block ambiguous crossing assignments. | Resolve touching digits and improve passive symbol placement. Review all electrical inputs. |
| 3. Reconstruct the filter | [Trace Q11–Q13 and F3](references.md#mixer-and-transistor-filter), solve the coupled capacitor nodes and model the loaded JFET follower. | Model bias dynamics and the remaining transistor operating points. |
| 4. Develop the delay | [Trace the 16 PT2399 pins](references.md#pt2399-delay), model the two clock-dependent losses and solve the loaded feedback control. | The internal clock, modulator and potentiometers remain approximate. |
| 5. Compare with hardware | Paused. Existing regression checks remain active. | Acquire paired audio and measured loads, confirm C40 and check jack switching before making hardware claims. |

Start from `main` and follow the [contribution guide](../.github/CONTRIBUTING.md#contributing-to-circuit2dsp). Reproduce the [independent scan baseline](scans.md#independent-layout-recognition-baseline) with `make recognition-report`.

| Status | Work |
| --- | --- |
| Delivered | [0.4.0](../downloads/v0.4.0/README.md) adds live reference controls, side-by-side originals, public source files, faded JPEG review, a matched NPN drive model and automatic WAV comparison. |
| Delivered | All library entries share one workspace. The two-stage RC ladder accepts one variable resistor with a controllable Vult export. [Studio controls](controls.md#adjust-a-circuit) |
| In review | [Studio WDF downloads](controls.md#export-wdf) for series and parallel passive networks. One set of wave equations generates Vult and C++17. |
| Delivered | Studio uploads, audition and Vult export for the verified RC, series RLC and ideal Sallen-Key circuits. A searchable library, contextual Inspector and [measurement tools](validation.md) share the active circuit. [Verified coverage](validation.md#verified-coverage) · [Audio comparison](validation.md#circuit-record-and-audio-comparison) |
| Delivered | Reviewed export matches the reference on 12/12 independent RC cases. Six controls cover open wiring and conflicting anchors. [Independent scan results](scans.md#independent-layout-recognition-baseline) |
| Delivered | OCR can read labels below or to the left of symbols in the independent offset-label regression at 72 and 96 DPI. A source-grid check withholds an uncorroborated value. [Label placement regression](scans.md#labels-below-or-to-the-left-of-a-symbol) |
| Delivered | Direct source crops recover a missing reference in a small-label RC case at 96 DPI and improve the manually bounded OCR benchmark on a published KiCad drawing. [Source crop results](scans.md#direct-source-crops-for-small-labels) |
| Delivered | Ink-based localization finds shifted labels at 72 and 96 DPI in a drawn RC regression. A decimal-ink check keeps ambiguous values in review. [Shifted-label results](scans.md#locating-shifted-labels-by-their-ink) |
| Delivered | Series RLC netlists support low-pass, band-pass, and high-pass outputs validated against ngspice and the Studio solver. [Model verification](validation.md#series-rlc-output-models) |
| Delivered | Scan review consolidates repeated crops and provides keyboard access to the next field that needs correction. Chromium and axe cover the incomplete review at 320 px. [Studio audit](testing.md#studio-upload-audit) |
| Delivered | Two additional layouts export with OCR labels at 96 DPI after wider localization and quarter-turn label recovery. The separate benchmark records numeric token and suffix errors and blocks both open-ground controls. [Additional layouts](scans.md#additional-low-resolution-layouts) |
| Delivered | [Passive network export](validation.md#passive-network-export) and [device graph inspection](import.md#component-labels-and-connectivity) extend text imports beyond the library. |
| Delivered | The CLI compares compiled Vult and ngspice at 64 mapped AC points and rejects a mismatched model. [CLI behavior](build.md#experimental-cli-validation) |
| Delivered | The two tilted 72 DPI regression drawings yield eight correct fields out of eight. The changed-value test still needs review. [Scan results](scans.md#additional-low-resolution-layouts) |
| Delivered | Drop one file, audition the result and run validation from the import panel. Studio identifies conflicting OCR readings and separates simulation from export status. [Import guide](import.md) |
| Next | Test new physical scans and improve changed-value coverage and the four unresolved 72 DPI cases in the original benchmark. |
| Delivered | [Diode networks](validation.md#diode-networks) support three explicit junction models, live probes, Vult export and DC and transient checks against ngspice. |
| Delivered | [Dark background images](scans.md#dark-background-images) support inverted RC drawings. [Studio input aliasing](validation.md#studio-input-aliasing) measures sawtooth and square wave smoothing before the circuit. |
| Next | Extend the matched-pair example to independent transistor circuits. Verify bias, dynamics and aliasing before generalizing the import rules. |
| Next | Evaluate upload, review and listening on physical devices and with assistive technology. Gather calibrated paired BMC011 captures for hardware validation. [Validation protocol](testing.md#physical-and-assistive-validation-for-circuit2dsp) |
| Candidate | Extend shared support for sheet hierarchy, nonlinear components, digital timing, and mixed-signal interfaces as independently verified examples become available. |

## Next ten checks

[Progress on checks 1–6](recognition.md) includes CircuitJS source comparisons, a clipped suffix regression, controlled illumination and rotation, automatic anchors and graph checks for two additional filter layouts. All 26 external drawings still need review. Measurements on real phone photos and additional symbol families remain open.

Keep the existing regression checks active. New comparative studies and hardware captures are paused. Record exact matches, incorrect drafts and abstentions separately. Keep development drawings out of the independent evaluation set.

| Priority | Work | Acceptance check |
| --- | --- | --- |
| 1 | Expand the independent scan set | Publish source links, licenses, annotations and reference netlists for new layouts. Reserve complete circuit families for evaluation. |
| 2 | Resolve low-resolution values | Retest decimal points and unit suffixes at 72 and 96 DPI with changed values. Increase correct fields without adding incorrect drafts. |
| 3 | Handle uneven illumination and tilt | Compare phone photos and inverted PDFs with flat originals. Report results per input type and keep broken wires blocked. |
| 4 | Suggest the search area and anchors | Measure IN, OUT and ground against annotated pins. Require review of ambiguous suggestions. |
| 5 | Trace junctions and crossings | Test paired drawings with and without junction dots. Check the complete pin graph and reject accidental shorts. |
| 6 | Read multi-stage passive drawings | Convert independent RC ladders and series RLC drawings. Compare reviewed netlists and generated Vult with the reference. |
| 7 | Sweep Studio oscillators | Measure folded energy and harmonic attenuation across the pitch range, including live pitch changes. Compare played audio and exported WAVs. |
| 8 | Reduce nonlinear aliasing | Compare oversampling factors on the drive and diode examples against a higher-rate render. Record residuals, latency and CPU cost. |
| 9 | Validate independent transistor circuits | Compare bias, gain, transients and distortion with ngspice before expanding automatic import. |
| 10 | Compare with physical hardware | Capture calibrated BMC011 input and output at documented settings. Report delay, RMS, peak and spectrum against predeclared limits. |

## Inputs

| Input | Conversion path | Required evidence |
| --- | --- | --- |
| Netlists in CIR, NET, SP, SPICE, NETLIST, or TXT | Interpret text, units, models, and subcircuits | Topology, parameters, supply, input, and output |
| Markdown | Locate an unambiguous netlist block or linked file | Netlist and available dependencies |
| Vector or text PDF | Preserve native lines, symbols, and text | Junctions, pins, hierarchy, pages, and cross-references |
| Scanned PDF, PNG, JPEG, or static GIF | Correct orientation and reconstruct the netlist from labels, symbols, and wires | Values and connections consistent with the schematic |
| Schematic or board photo | Account for perspective and glare. Compare board sides with the pinout and parts list | Trace continuity, vias, orientation, and pinout. Internal layers and firmware need supporting evidence. |

These inputs describe the roadmap. Current format and topology coverage is recorded separately. [Project record](validation.md#verified-coverage) · [Image and text intake](https://github.com/mdmarinato/circuit2dsp/pull/31)

## From input to code

1. Identify the content and relevant pages. Prefer native text and geometry and preserve provenance for each observation.
2. Build a graph with components, pins, nodes, values, units, and supporting evidence. Distinguish crossings from junctions, check supplies, and flag ambiguous values. Add OCR passes when measurement shows a benefit.
3. Validate the graph against pinouts and electrical rules. Block automatic export for material open pins, inconsistent connections, or missing models. Locate uncertainties in the input. Treat external schematic readers as sources of proposals and require source evidence for each accepted pin, value, and suffix.
4. Simulate the reviewed circuit in ngspice and compare compiled Vult against it. Check DC operating points, small-signal response, and transient behavior where relevant. Record device models and approximations so agreement with SPICE can be scoped to the reference circuit and conditions. For digital circuits, check levels, vectors, state, reset, clock, timing, and firmware where applicable. Verify hybrid blocks and their interactions.
5. Render with the same stimulus, amplitude, frequency, settings, supply, initial state, load, and sample rate as the reference. Measure each output separately and disclose DC removal or listening gain.

## Criteria for a 1:1 claim

| Layer | Acceptance criterion |
| --- | --- |
| Circuit | Match components, values, polarity, and the pin-level graph, including supply, controls, and outputs. Equivalent node names are acceptable. |
| Code | Compile and run Vult with reproducible stimuli, nominal settings, extremes, and input/output conditioning. |
| Behavior | Compare against independent simulation and a physical capture when available. Measure relevant amplitude, offset, frequency, transients, and spectra. Digital state transitions must match within a defined timing window. |
| Audio | Compare captures with known stimulus and settings. State the error, alignment, and predeclared tolerance for each output. Compare distributions and spectra for noisy or stochastic parts. Demos with unknown settings can support a listening comparison. |
| Automation | Run representative files from upload through audio and code generation. Report correct results, errors, and abstentions with denominators. |

The [Studio catalog report](build.md#studio-catalog-coverage) checks automatic exports and reviewed models separately. The Monotron branch counts as one automatic export. The full instrument uses a reviewed model.

Publish examples with provenance, netlist, Vult, stimulus, and measured results. Identify handwritten reference models and converter-supported circuits.

## Source catalog and recognition

- Select references from the catalog and other sources by the capability each design can exercise. Preserve official identity and category, technical classification, revision, dependencies, and file rights. [Source catalog](catalog.md#schematic-sources)
- Review each module's schematic and pinout, save a reference netlist, and prepare test cases. Distinguish consultation rights from redistribution and training rights. Record photos or examples with known conditions when available. Generated stimuli support conversion and testing without reference audio.
- Measure 96 and 72 DPI degradation with tilt, noise, and compression. Add independent layouts and physical photos. Separate development and evaluation by circuit family before degrading the inputs. Track symbols, fields, pins, wires, and review corrections. Keep user uploads out of training by default.
- Preserve the controlled scan benchmark and publish separate results for full modules and independent layouts. [Degraded scan benchmark](scans.md#degraded-scan-benchmark) · [Independent-layout benchmark](scans.md#independent-layout-recognition-baseline)
- **BMC011 reference:** the Wave Animator supports compatible color signal-page scans of the audited revision. Physical validation requires a paired capture. [Module guide](bmc011.md#bmc011-wave-animator) · [Record](../database/circuits/bmc011/record.json)

## Integrated Studio direction

Keep the active circuit, controls and validation evidence together. Extend coverage through reproducible fixtures, independent comparisons and documented limits. Prioritize physical validation and assistive technology testing before making broader fidelity or accessibility claims.
