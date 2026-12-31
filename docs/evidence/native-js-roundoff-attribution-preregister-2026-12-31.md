# Preregistered high-precision attribution of the remaining JS refusals

The [common-rate cohort](native-adaptive-rate-2026-12-31.md)
selected 384 kHz ordinary for all higher-Q decks. Four outputs
refused only the unchanged original-vs-candidate compiled JS
1e-9 V/V agreement gate, although native waveform, frequency,
nominal and oriented-sum tests passed. Independently investigate
the source of the discrepancy before considering any new
candidate or comparison policy.

Freeze the exact checkpoint 122 report and eight 384 kHz
ordinary observations: the four refused higher-Q draw 0 C/L
and draw 4 C/L, plus the four passing controls draw 1 C/L
and draw 0/4 R. Reproduce the actual original direct-form
compiled Vult JS (J) and candidate joint compiled Vult JS (C)
on the identical impulse and nonimpulse input. Require both
prior trace hashes and the candidate compiler hash to match.

For each same binary64 high-rate interpolator input, evaluate
two independent high-precision direct difference equations:

- D: Decimal coefficients constructed directly from the frozen
  physical binary64 component values and exact ordinary
  bilinear rate constants, before normalization.
- R: Decimal representation of the exact binary64 normalized
  coefficient values emitted by the original JS (round-tripping
  literals). Use the same difference equation, not the original
  transposed binary64 recurrence.

Use Decimal precision 70 digits, repeat at 90 digits, and
round the high-rate result once to binary64 before an independent
long-double full causal FIR/downsample with the existing exact
binary64 taps. Retain output hashes and verify the 70/90
binary64 results agree within 1e-13 V/V. The Decimal input is
the common actual binary64 interpolator output, not an
alternative interpolation. Require extended precision support;
do not silently fall back to ordinary floating point.

Record the separate peak residuals R−D (coefficient representation),
J−R (original compiled recurrence), C−D (candidate deviation),
C−J (actual original gate) and C−R. Verify the additive closure
C−J = (C−D) − (R−D) − (J−R), record its residual and the actual
worst sample and component signs. Compare the two independent
references with the existing discrete spectral theory on
the same frequencies as a cross-check, without claiming a
new physical model.

Repeat the full 16-stimulus population. No 1e-9 V/V threshold
change, no substitution of a favorable reference for the
original JS comparison, no product admission or promotion of
the four refused rows. A measured attribution is a diagnosis;
a separate prospective study must qualify any revised candidate
or reference contract on all 40 outputs.
