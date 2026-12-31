# Preregistered actual scalar-bit transport attribution

The [fixed feedback comparison](native-holdout-output-feedback-2026-12-31.md)
uses the historical host's ten-significant-digit decimal serialization.
Although that serialization round-trips to the same binary32 value,
parsing it directly as binary64 does not generally produce the exact
binary32 magnitude. At a transfer magnitude near 1.5e-6, the transport
residual could dominate the gain error left by a DC notch. This is
a hypothesis, not a correction of a prior result.

Freeze all eight filters, all seven observations, both stimuli,
partition/fresh/reset checks and unchanged rate, mapping and horizon
from checkpoint 139, report SHA256
`712e62605b3fd24640f7bf026b0a2892462209ff3338d42d5358dd934f50f44f`.
Extend the actual C++ harness only at its output boundary: capture
the original %.10g decimal scalar A, %.17g pre-output D, and the raw
32 bits of that very scalar via memcpy into a uint32_t with eight
hex digits. Decode the numeric bits into binary32 then exactly widen
to binary64 E. Reject malformed/nonfinite tokens, count mismatches,
a decimal-to-binary32 bit mismatch, or an independently replayed
quantizer bit mismatch. Apply deliberate one-bit corruptions as
negative controls. The decimal A and pre-output D hashes must match
139 for each mode/stimulus; verify compiled upstream identities and
all compiled JS traces exactly again.

Measure the historical A and exact E independently with the same
candidate/stable/original waveform, relative-frequency, tail, nominal
and state gates. Retain all former dispositions; report any new
diagnostic disposition separately, never silently replace a historical
gate. On the entire frequency grid, telescope A minus D into
E minus D (actual output quantization) plus A minus E (decimal
transport), retaining complex contributions at the worst gain/phase
points of both A and E. Compare with independent extended precision
DFT at those selected points and report closure using the existing
1e-12 + 1e-8*abs(total) allowance.

Repeat all 56 pairs and retain refusals or tool failures. Only after
this measurement consider a separate prospectively frozen broader
binary32 capture contract. Do not alter the product/default/native
wrapper, rates, prior numerical gates or release claims.
