# Preregistered constrained output-residual feedback

The [sustained peak attribution](native-sustained-peak-attribution-2026-12-31.md)
(frozen SHA256 `967269b832dce903ec6e610e01050f6d188adcc05dc55e9a195e0caa9ecbd166`)
finds two refusals dominated by final output quantization, and
no pointwise binary32 representability impossibility on the
measured samples. Unconditional nearest-D rounding refuses
inductor coherence. Freeze a bounded causal output-only study.

Use the seven observation/stimulus rows from that attribution
with the existing fixed policy (Nyq1 for C, baseline for R/L).
Add the selected impulse observations for high narrow C/R/L,
high moderate C/L, low broad C and low moderate C (the frozen
16384 extended horizon, not the original refused short impulse).
All fourteen rows use the second independent frozen rates/mappings,
inputs and references. The two high narrow 0.8 rows are targets;
all twelve others are controls. Reproduce complete actual prior
A/D/E/bit and C/S/J hashes and numeric outcomes for the unbounded
fixed policy. No switching rates, amplitudes, horizons or gates.

Freeze six candidate variants: limits B = 7e-8, 7.5e-8, 8e-8 V/V,
each with two debt updates (bounded carry and reset on correction).
These are pre-output deviation limits, not new qualification
thresholds. For each sample let d be actual binary64 pre-output,
r the previous output-error state, a = d + r (R/L) or d − r (C).
Compute proposal p = round32(a), nearest-to-d q = round32(d).
If abs(q−d)>B, record an impossible cap and emit q. Otherwise
retain p if abs(p−d)<=B. If not, clamp a into [d−B,d+B],
round binary32, step one representable code toward q if its error
still exceeds B, and fall back to q if necessary. Record whether
the emitted code differs numerically from p. For carry, update
r = clamp(a−emitted, −4B,+4B). For reset, set r to zero on
correction or impossible cap, otherwise use the same bounded carry
update. Record state saturation separately. Reset and new instance
start with zero state. Every operation is binary64 except the actual
output projection; no dither, FMA, coefficient adjustment or
upstream arithmetic changes.

Run actual compiled native output stages with raw binary32 bits,
pre-output binary64, bounded state and correction/saturation/
impossible witnesses. Independently replay every emitted code,
state and flag. Require exact upstream traces across all variants,
fresh and partition identity, deliberate reset negative, and bit
corruption control. Report every cap failure (including no
representable code within B) and all measured numerical refusals.
Qualify only under the unchanged actual 1e-7 absolute waveform,
C/S 1e-9 reference, precision, 0.001 dB/0.01 degree coherent or
impulse frequency, tail and nominal gates, with state and cap
integrity. Keep original J comparison separate. No historical
pass/refusal is overwritten. Report recovery on both targets and
preservation of all twelve controls for each fixed candidate.

Repeat the complete actual experiment. A winner, if any, is
only a candidate for separate prospective cross-population and
real ABI verification; no production, release or hardware claim.
