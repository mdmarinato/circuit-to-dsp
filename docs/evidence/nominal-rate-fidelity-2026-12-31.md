# Nominal-frequency and internal-rate fidelity

The [preregistered population and targets](nominal-rate-fidelity-preregister-2026-12-31.md)
separate nominal analog agreement from the mapped implementation
test. Reproduce with
`python -m scripts.check_nominal_rate_fidelity`. This is a diagnostic
of fixed internal transfer functions, **not** a working oversampler
or a change to the 48 kHz product.

## Complete independent comparisons

All 15 physical decks (three families, nominal plus four deterministic
tolerance draws), 40 oriented output observations and 320
rate/mapping observations were measured without changing the frozen
denominator. The maximum normalized complex discrepancy against ngspice
was 0.001228 of the physical-reference allowance on nominal frequencies
and 0.001331 of the allowance on mapped frequencies. Independent
discrete evaluation versus mapped ngspice had a maximum ratio of
0.001332 of that allowance. All evaluated binary64 poles were inside
the unit circle (maximum magnitude 0.9975068219); no native binary32
qualification is implied.

For the diagnostic target of maximum 0.5 dB and 1 degree over
20–20000 Hz, the number of qualifying observations at each rate is:

| Internal rate | Ordinary bilinear | Single-anchor prewarp |
| ---: | ---: | ---: |
| 48 kHz | 5/40 | 5/40 |
| 96 kHz | 5/40 | 10/40 |
| 192 kHz | 20/40 | 30/40 |
| 384 kHz | 40/40 | 40/40 |

The per-observation minimum tested rates are:

| Minimum rate | Ordinary | Prewarp |
| ---: | ---: | ---: |
| 48 kHz | 5 | 5 |
| 96 kHz | 0 | 5 |
| 192 kHz | 15 | 20 |
| 384 kHz | 20 | 10 |

A 384 kHz internal transfer meets this particular target for all
observed outputs, but it is not a recommendation to run all products
at 8x. The nominal existing RC low-pass at 48 kHz has 9.09994 dB
maximum in-band magnitude discrepancy and −12.99828 dB at the
separate 21600 Hz edge; these recover the known mapping distinction.
At 192 kHz ordinary, its maximum in-band discrepancy is 0.3180 dB.
For the higher-Q nominal RLC, ordinary 192 kHz still has maximum
phase error 1.745 degrees, while prewarp meets the diagnostic
target at 192 kHz on the resistor and 96 kHz on the inductor;
the capacitor requires 384 kHz. Across the entire frozen population
the worst ordinary/anchor-prewarped 48 kHz magnitude differences
are 18.70984/18.06942 dB, respectively. At 384 kHz they are
0.16664/0.15588 dB respectively (phase 0.43589/0.20661 degrees).
An anchor correction does not guarantee broadband fidelity.

## Compiled separation and remaining gates

The first compiled pass exposed twelve tool blocks because the
diagnostic source omitted the pinned Vult interface note/control
functions; all forty independent reference rows already measured.
Adding the required inert interface functions, without changing
any coefficient, stimulus, comparison limit or population, produced
the same entire reference rows and 12/12 successful compiled
JavaScript spot checks. Maximum compiled-versus-discrete magnitude
difference was 4.133e-5 dB, maximum phase difference 2.545e-7 degree,
and maximum final 256-sample peak 1.722e-39 V/V. Numeric constants
fix each recurrence independent of the compiler's default sample
rate; the impulse grid interprets the declared internal rate. It
does not simulate audio conversion to/from the rate.

The measured target is a finite sampled-band diagnostic, not a
whole-band bound. No actual interpolation, downsampling, latency,
alias, CPU, native precision, physical loopback or DAW measurement
was included. Next priority: preregister a genuine oversampled host
path with fixed anti-image/anti-alias filtering, compare its
base-rate output and residual to the nominal analog reference and
record stop-band rejection, delay, state/reset and CPU separately.
A product profile must still pass the original and new independent
gates; a rate prediction cannot authorize it.

Two corrected complete runs were byte-identical (294092-byte JSON,
SHA-256 `193540c7b5cdf90b812c90d79217a4524419c8d59dbe99b231f0d2dd27c610ec`).
Five focused regression tests cover population identity, independent
voltage conservation/mapping, invalid controls, a real high-Q
ngspice comparison and the actual compiled prewarp spot. None
modifies the ordinary CLI/export or capture boundary.
