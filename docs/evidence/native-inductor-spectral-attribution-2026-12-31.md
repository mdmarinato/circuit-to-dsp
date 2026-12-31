# Native inductor residual has a different spectral floor

[Preregistered attribution](native-inductor-spectral-attribution-preregister-2026-12-31.md)
· [Physical-state comparison](native-physical-state-precision-2026-12-31.md)

All eight observations (two recurrence forms, two prior inductor
refusals, two prior qualified controls) reproduced their exact 110
candidate JS and native scalar impulse identities. No recurrence,
FIR, rate or threshold was changed. Reproduce with
`python -m scripts.check_native_inductor_spectral_attribution
--prior previous.json` using the exact pinned 110 report.

The lower band edge is difficult because the high-Q inductor's
theoretical magnitude at 20 Hz is only about 1.55e-5 V/V.
The waveform criterion is absolute, while the frequency criterion
is relative to that small magnitude. The full nearest-binary32
rounding of the otherwise-qualified JS output is **itself a
frequency refusal** for all four inductor/form rows. This is a
measured spectral consequence of one sequence of rounded samples,
not an impossibility proof for all scalar binary32 sequences.

For the ordered two-word inductor, maximum magnitude errors in dB:

| Rate | J: original JS | Q: rounded base | R: rounded internal input JS | P: native-kernel projection | A: actual native host |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 96 kHz | <1e-6 | 0.0160205 | 0.0221857 | 0.0409348 | 0.0410672 |
| 192 kHz | <1e-6 | 0.0067634 | 0.0261767 | 0.0025759 | 0.0026471 |

The unchanged implementation limit is 0.001 dB; both actual native
rows remain refused. Their worst gain points occur at 20 Hz.
The compensated rows likewise refuse (0.010859 and 0.004766 dB).
Every layer of all four positive-control form/case pairs meets the
frequency gate. Do not treat a difference between two layer maxima
as an additive causal attribution: complex contributions telescope
at each identical frequency.

At the worst gain points of the ordered cases, the magnitudes of
the final base rounding, input rounding, recurrence and residual
host differences are approximately:

| Rate | Q−J | R−Q | P−R | A−P |
| ---: | ---: | ---: | ---: | ---: |
| 96 kHz | 2.867e-8 | 6.831e-8 | 1.126e-7 | 2.367e-10 |
| 192 kHz | 1.224e-8 | 3.519e-8 | 4.272e-8 | 1.290e-10 |

They are not all in phase, so their magnitudes do not sum to the
actual spectral error. The independent sample-difference DFT
reconstructed each actual complex residual within the preregistered
allowance (worst normalized closure 0.010399). Actual A and projected
P are not byte-identical; their small waveform differences are
retained. The independent long-double DFT at the actual worst points
differed by at most 1.473e-15 V/V from the binary64 sum, ruling out
that summation as the main observed discrepancy.

Next prospectively test first-order quantization-residual feedback
at the rounded high-rate input, scalar kernel output and final
base-rate output separately and jointly on the same frozen
population, instead of relaxing the frequency threshold. Treat it
as an experimental numerical realization and verify complete
waveform, frequency, state, reset and nominal gates. Only the actual
native host, not its kernel projection, can qualify.

Two complete 60695-byte JSON reports were identical (SHA-256
`da0421917bc6aaef381ea4886e9bb35e86db65e28a040f7571f133e4a73df4d2`).
Eight focused regression tests passed. No existing frequency
refusal, ordinary export or product qualification changed.
