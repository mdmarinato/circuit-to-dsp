# Varied series RLC candidate non-impulse qualification

[Roadmap](../roadmap.md) · [Explicit candidate CLI](experimental-mna-series-candidate-cli-2026-12-30.md)

Base: 43049d60e467b5f5514237a0dfb3c79e4234c75e.

The three original series RLC examples were impulse-qualified. This
separate, predeclared experiment checks 15 deterministic value and
element-order combinations, plus one weak-damping guard. It calls
the actual opt-in product conversion into a private temporary
directory, independently computes the bilinear impedance-ratio
difference equation, and compares original and candidate compiled
JavaScript plus the candidate's C++ float32 host. The stimulus has
4096 samples and includes a 0.125 V dyadic step and seeded integer
noise with zero gaps and tail. All values are exactly representable
in binary32. No audio or external reference files are used.

    python -m scripts.check_mna_series_variants

The JS reference and original/candidate waveform limits are 1e-10 V
peak; the added native waveform gate remains 1e-7 V, as in the
previous impulse cross-audit. No limits or population entries are
changed after seeing the results. R, L, C below give the element
order from input to ground; the last element is observed.

| Stratum (R, L, C) | Orders | Native non-impulse result |
| --- | --- | --- |
| Reference (300 ohm, 100 mH, 100 nF) | all six permutations | 6 passed |
| Damped low (1 kohm, 220 mH, 470 nF) | RLC, LCR, CRL | 1 passed, 2 failed |
| Higher frequency (220 ohm, 10 mH, 10 nF) | RLC, LCR, CRL | 3 passed |
| Loaded (680 ohm, 47 mH, 47 nF) | RLC, LCR, CRL | 3 passed |
| Weak damping (0.001 ohm, 100 mH, 100 nF) | RLC | correctly guarded |

All 15 candidate exports passed the existing impulse gates. All
15 then passed the independent JS difference-equation comparison
and the original/candidate JS comparison. The separate, stricter
non-impulse qualification remains incomplete: 13 cases passed,
two failed the native/JS waveform check. The damped-low RLC and
LCR orders measured 1.94e-7 V and 1.70e-7 V respectively, over the
predeclared 1e-7 V gate. The alternate CRL order passed at 8.70e-8 V.
The weak-damping control returned the two-state coefficient/pole
guard before creating an export. The overall command returns
nonzero and the two failures remain failures.

Six regression tests cover population identity, deterministic
stimulus, independent KVL, explicit rejection of a missing-tool
error as a false guard success, the real weak-damping scope
control, real varied/topology cases and a deliberately perturbed
native result. Run:

    python -m unittest discover -s tests -p test_mna_series_variants.py -v

The qualification is offline, ideal passive and compiled host
evidence, not a hardware or DAW claim. It does not modify the
existing export option or default. Next, investigate dimensionally
balanced voltage/current state coordinates and require the
non-impulse check before candidate publication; do not waive the
two observed failures.
