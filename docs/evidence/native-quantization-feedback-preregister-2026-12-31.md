# Preregistered scalar quantization-residual feedback

Base: `4fa68941b3a4fe351bde239292072ece00cfa360`. The
[spectral attribution](native-inductor-spectral-attribution-2026-12-31.md)
found the two remaining ordered inductor refusals at the 20 Hz
band edge. Even nearest-binary32 rounding of the full candidate
JS impulse misses the existing relative-frequency limit, and
input rounding and recurrence add further complex residual.
This is not proof that every possible scalar rounded sequence
must fail.

Test a deterministic first-order rounding-residual feedback
realization, without dither, frequency fitting, threshold changes,
or changed physical coefficients. The current ordered two-word
physical state, wide FIR taps and accumulation, scalar binary32
I/O, two stimuli, frequency grid and causal 64-sample resampling
delay are preserved. The previous 15 ordered baselines (13 pass,
two frequency refusals, 15 waveform passes) must reproduce exactly
against the checkpoint 110 report SHA-256
`ec001453aa2b66f26ebc80944db7bc9151a880486fef6f78cbd2eb2b51fb2025`.

## Four explicit alternative realizations

At a rounding boundary use adjusted value = desired value + previous
rounding residual, emit the ordinary rounded scalar, and carry
adjusted value minus emitted scalar to the next sample. Initialize
the residual at zero on full reset; do not reset it at block
boundaries.

1. **input only:** in the native widened polyphase host, carry
   binary64 residual at the high-rate interpolator's scalar cast.
2. **kernel only:** preserve the existing ordered two-word states
   and scalar observation pair; add the previous output residual
   to the low observation word, then use explicit binary operation
   boundaries (TwoSum) to return the high scalar and retain the
   residual. Test the actual emitted native Vult code.
3. **output only:** in the widened host carry binary64 residual at
   the final base-rate decimator cast.
4. **all three:** the three independently declared residual states.

Factor one has no interpolation/decimation cast stages; input-only
and output-only must be exactly unchanged there. Kernel feedback
still operates. No variant selects a different rate or substitutes
a passing observation.

Run all fifteen previously frozen selections for every alternative
(60 attempts plus reproduced baseline), both actual compiled JS
and native C++ as appropriate. Reference the original direct-form
JS traces with the existing 1e-9 V/V candidate-JS agreement gate,
1e-7 V/V native waveform gate (both candidate and original JS),
0.001 dB and 0.01 degree independent multirate implementation
limits, and the original impulse tail limit. Nominal frequency
target remains separate. Record per-stimulus traces, source and
host identities, peak errors, frequency and waveform pass/fail,
and every refusal or tool failure. Quantization feedback is not
assumed to improve every point of the band.

Repeat the prior three irregular-block/reset controls for each
explicit form, including a real kernel reset negative control and
fresh deterministic initialization. Repeat both original inductor
refusals in any winning variant to confirm determinism, and retain
every previously qualified/refused baseline. This is numerical
research, not a product admission, production change, general
noise/alias guarantee or actual DAW qualification.
