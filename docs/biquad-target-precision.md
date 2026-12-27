# Fixed biquad target-precision gate

This preview gate covers the specialized 48 kHz Series RLC (low-pass,
band-pass, high-pass) and unity-gain Sallen-Key biquad exports. It checks
stability of the **coefficient polynomial**, not bounded behavior of every
rounded sample/state sequence. It does not certify generic passive or WDF
realizations, arbitrary user Vult, a different compiler, another sample rate,
FMA/flush behavior, real-time execution, or physical fidelity.

## Reproduction on preview base `a0b2ce08bab6d1dae9559484dd1939e63c1f6927`

The authored circuit is R1=1 Ω from IN to A, L1=1 H from A to OUT, and
C1=1 F from OUT to ground. Vult 0.4.15 produced the constants
`1.99997916645` and `-0.999979166884` as feedback multipliers.
The compiled Vult JavaScript (Chromium, unwrapped numeric state) used
binary64 values with positive strict margin `1 - k1 - k2`.
The native generated C++ added an `f` suffix and rounded to binary32:
`k1=0x3fffff51`, `k2=0xbf7ffea2`. The strict margin became exactly
zero, so the native denominator had a unit pole.

| Authored capacitance | JS strict margin | Native strict margin |
| --- | ---: | ---: |
| 0.95 F | 4.54 × 10⁻¹⁰ | 0 |
| 1.00 F | 4.34 × 10⁻¹⁰ | 0 |
| 1.05 F | 4.14 × 10⁻¹⁰ | 0 |
| 1 mF | 4.34 × 10⁻⁷ | 3.58 × 10⁻⁷ |
| 100 nF | 4.34 × 10⁻³ | 4.34 × 10⁻³ |

The raw native numeric kernel, before host clipping or nonfinite masking,
held its seeded zero-input canary state at 0.25 after 2 million samples.
With the same initialization rule (state 1 = 0.25, state 2 = k2 × 0.25),
the compiled browser JavaScript decayed to −1.39 × 10⁻¹⁰. A native-only
one-ULP mutation of k2 to `0xbf7ffea1` gave margin −2⁻²⁴. With a unit
impulse it first became nonfinite at zero-based sample 437,164 in the tested
C++ `-O2 -ffp-contract=off` build. This mutation was an intentional
negative control, not the behavior of the unmodified canary.

## Export behavior

The gate encloses the pinned Vult compiler's 12-significant-digit decimal
lowering with a full unit in its last decimal place. Then it encloses both
JavaScript binary64 and native binary32 target rounding. All three strict
second-order Jury conditions must hold over the coefficient rectangle for
denominator `1 + a1 z⁻¹ + a2 z⁻²`. Calculating the interval inequalities
exactly prevents the check itself from hiding a zero margin.

An unproved biquad may still be inspected as a source graph. Hosted graph
responses identify `second_order_target_precision` without a model netlist;
direct Vult conversion and analysis refuse it, and a generic realization
does not silently replace it. The automatic local CLI uses the same
exporter and refuses before writing Vult. The accepted ordinary RLC LP/BP/HP
and Sallen-Key example sources matched the preview base byte for byte.
The ordinary low-pass and Sallen-Key were also compiled as Vult JavaScript
and raw target-float C++ and downloaded from Studio on both local mounts.

The significant-digit enclosure depends on the pinned compiler in
`package-lock.json`. Requalify the emitted literal representation and
native type before changing compiler or backend. No stable-release,
production or native plug-in-host behavior was tested for this change.

```sh
PYTHONPATH=tests:. python -m unittest test_second_order_precision
```

## Separate F08 zero-input rounding falsifier

The coefficient certificate above does not imply exact zero after a finite
number of samples. An authored C99 probe illustrates an even narrower
counterexample: the zero-input recurrence `x[n+1] = (3/4)*x[n]`, realizable
as a degenerate second-order section with strictly stable polynomial
`z*(z-3/4)`, can have nonzero **fixed points** after binary32 rounding.
With gradual underflow, state magnitudes of one or two subnormal units
(each unit is `2^-149`, about 1.4e-45 in the state units) round back to
the same bit pattern after each multiplication. In exact arithmetic the
same seeds contract. At coefficient 1/2, one unit is a halfway case that
rounds to zero, while three units round to two; both signs were tested,
including signed zero.

The independent oracle uses exact Python fractions in subnormal grid units
and ties-to-even integer rounding. The C99 probe checks the binary32 type,
rounding mode, subnormal input/output preservation and representative ties;
unsupported mode exits with code 77 and the test records a skip, not a
qualification. It does not change the process floating-point settings.
This was executed on Linux x86_64, AMD EPYC 9V74, GCC 14.2.0
(Debian 14.2.0-19) with `-std=c99 -O2 -ffp-contract=off -fno-fast-math`:
4,356 state words matched bit for bit.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests:. python -m unittest test_binary32_zero_input_probe -v
```

This is not the current generated biquad kernel, an audible-effect claim,
a backend equivalence test, or a reason to weaken or broaden the existing
coefficient gate. Flush-to-zero and alternate runtimes were not qualified.
