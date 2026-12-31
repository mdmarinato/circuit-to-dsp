# Preregistered causal nominal-rate selection and common-deck verification

The [internal rate study](nominal-rate-fidelity-2026-12-31.md)
compared 15 fixed RC/RLC decks, 40 oriented physical-voltage
observations and all eight rate/mapping combinations. Its
internal transfer model was not a rate selector for the actual
base-rate host. The subsequent [native diagnostic ABI](native-diagnostic-plugin-abi-2026-12-31.md)
and [callback resources](native-plugin-callback-resources-2026-12-31.md)
qualified small fixed implementation populations; they did not
solve separate nominal accuracy across the component-tolerance
draws. This research selects a rate for a shared physical deck,
not a product admission.

Freeze the same 15 decks (three families, nominal and four
deterministic draws each), 40 oriented outputs, original
frequency grids and all 320 candidate observations. Verify the
exact checkpoint 100 report hash, reproduce the entire
internal-rate mapping records, then independently obtain
nominal ngspice voltages and impedance-divider checks with the
same reference allowance. Compute the full causal base-rate
transfer via the existing image-sum formula for all eight
(rate, ordinary/prewarp) pairs, including matching FIR and
declared delay. Only the nominal comparison may remove the
declared host delay; raw waveform and conservation retain it.

Before compiling or rendering, choose the smallest candidate
internal rate for which **every** output of that deck meets the
same sampled nominal 20–20000 Hz limits of 0.5 dB and 1 degree.
Prefer ordinary mapping in an equal-rate tie. Preserve the
entire candidate table and report no eligible pair rather than
silently widening the limits. Also report the independent
minimum for each output and the additional cost of imposing a
common rate/mapping. An independent output choice does not
qualify a simultaneous circuit, because mixing rates/mappings
can violate the oriented voltage relationship.

Measure the one preselected common candidate for each of the
40 observations with the actual original direct-form compiled
JS, ordered physical-state compiled JS and actual joint
residual-feedback native C++ host, using the existing impulse
and nonimpulse, tail and source identity checks. Require the
unchanged 1e-9 V/V candidate-vs-original JS, 1e-7 V/V native
absolute waveform, 0.001 dB/0.01 degree implementation gates,
and the separate nominal limits. Re-exercise the real
nonimpulse with irregular partitions, fresh initialization
and deliberate reset negative control. Do not switch a
refused selected observation to a different mapping/rate,
drop a draw, or substitute a theoretical pass.

For each complete deck reconstruct the oriented voltage sum
on both raw stimuli and compare original JS outputs and native
outputs to the same independent pure binary64 causal wire
(interpolator/decimator). The JS sum allowance is number of
outputs times 1e-9 V/V; the native sum allowance is that plus
number of outputs times 1e-7 V/V, derived from the original
separate waveform allowances. This independently tests
orientation and common-rate/delay bookkeeping; it is not a
replacement for any per-output gate. Deliberately omit the
last oriented output and require it to refuse the aggregate
bound on at least one stimulus. Record raw hashes and
conservation failures.

Publish the full fixed cohort, selection reasons, measured or
blocked attempts, prediction and actual nominal errors,
state/control results, separate qualification and resource
factor estimates. Repeat the entire result. No target is
relaxed, no production solver/default/export is changed, and
no universal physical, adaptive runtime or DAW admission
results from this finite research population.
