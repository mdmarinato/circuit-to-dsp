# One-node ideal switch oscillator, offline lab

This typed lab profile solves one finite-resistance, hysteretic ideal switch
circuit. It does not read SPICE or CAD. It produces only a numeric JSON receipt
and is not connected to Studio, audio, code generation or plugin export.

```sh
python -m circuit2vult.ideal_self_sensing_sw fixtures/ideal-self-sensing-sw/startup.txt
PYTHONPATH=tests:. python -m unittest test_ideal_self_sensing_sw
```

The profile declares an unloaded observation of `OUT` relative to `0`, a
fixed DC supply from `VDD` to `0`, a pull-up from `VDD` to `OUT`, a
capacitor from `OUT` to `0`, and an initially OFF switch across that capacitor.
The switch senses the same two contacts; there is no separate square output.
All numbers are decimal SI. Supply takes volts, pull-up takes ohms, capacitor
takes farads then initial volts, and switch takes RON, ROFF, VT, and VH in
that order. Extra elements, changed contacts, an external load and alternate
switch behavior are rejected.

For each switch state with resistance Rs, the RC sees equilibrium
VDD / (1 + Rp/Rs) and time constant C * Rp / (1 + Rp/Rs).
The switch closes at VT + VH and reopens at VT - VH. A cycle exists only
if the OFF equilibrium is above the close threshold and the ON equilibrium
is below the reopen threshold. Startup begins at the declared capacitor
voltage, which must be at least zero and lower than the close threshold.
The receipt distinguishes the first close/reopen from steady charge/discharge.
There is no switching delay, noise, parasitic effect, loading, or physical
hardware claim.

The authored fixture gives a first close near 1.146013 ms and a steady
frequency near 1277.399 Hz. An independently written ngspice deck in the
tests checks startup, steady period, charge/discharge, peaks and troughs;
a second capacitance exercises the same assertions. The ngspice comparison
uses maximum 50 ns transient steps. These are not external holdout passes.

An upstream example of this *family* is André Leite's
[Dune vignette, pinned BSD-3-Clause source](https://github.com/milkway/dune/blob/4e82d10fc7c3acaf8738d3b4e090d13074745a04/r/vignettes/defaults.Rmd#L57-L64).
Its original SPICE is not included or accepted by the typed lab solver.
The authored fixture uses different values and startup conditions. Native
external qualification remains open (Gate 8).

## Native report-only inspection

Hosted Studio can inspect an untouched short native SPICE file in this family.
Use the regular file picker or POST it with `Content-Type: text/plain` to
`/circuit-graph`. Studio offers a downloadable JSON receipt, not a circuit
replacement. The typed offline command above still only accepts the typed
profile, not native SPICE.

The narrow native grammar requires a plain first-line title, one DC voltage
source, one pull-up resistor, one capacitor with explicit `IC`, one SW with a
literal RON/ROFF/VT/VH model, one short `.tran <step> <stop> UIC` card, and
`.end`. The switch's power and control terminals must both span the capacitor.
An omitted switch hint is accepted only when the declared initial voltage is
strictly below the lower switching threshold, where OFF is unambiguous.
The receipt distinguishes this from a literal OFF hint. No directives are
executed; the reported transient arguments are source metadata, not proof
of a simulated waveform, solver convergence or the requested grid's accuracy.
Direct conversion, netlist projection, and analyze/export requests are refused.

The untouched Dune literal linked above has SHA-256
`a39f88eb62cd9e994acba310c56000217e0713633c7169535df76cd210271aef`
for the exact bytes between its R string quotes, without an appended newline.
The report-only path gives its analytical steady frequency as 1168.376 Hz.
Neither this report nor the authored offline fixture closes external
conversion qualification (Gate 8).

## Offline C99 numeric probe candidate

The separate command below reinspects the exact native SPICE bytes. It emits
C99 source to stdout, without running SPICE. It is not a Studio export route.

```sh
python -m circuit2vult.native_self_sensing_sw_c99 /path/to/strict-native.cir --sample-rate 48000
C2D_SW_NUMERIC_EVIDENCE=1 PYTHONPATH=tests:. python -m unittest test_native_self_sensing_sw_c99
```

The C99 API uses caller-owned `c2d_sw_state`, initialized by
`c2d_sw_reset`, and `c2d_sw_process` writes voltage and switch-state samples
into caller-owned arrays. The first sample is exactly the intended initial
condition; state persists across blocks. Representable threshold events use
the post-transition switch state. The closed form preserves time across
thresholds between samples; at most one period wrap is possible in each
sample. There is no dynamic allocation, event iteration or dependence on
block length. Identical block splits are checked on the same compiled build,
not promised bit-for-bit across different math libraries.

The only rates are 44.1, 48 and 96 kHz. The period must cover at least eight
samples, each dwell must be at least one thousandth of a sample, and startup
and period must be at most 60 s. Unsupported loads and ambiguous native
syntax still fail before emission. These checks are numerical guardrails:
this is raw ideal sampling without bandlimiting or oversampling. The
switch-state edge is discontinuous, the capacitor voltage has slope changes,
and a sufficiently short dwell may be invisible in the sampled state.
No claim of alias-free sound, measured device fidelity, real-time scheduling,
or plug-in qualification follows from this test. Gate 8 remains open.

For the two authored numerical cases (270 and 4400 ohm RON), the C99
pointwise maximum error against the independent analytic voltage was
1.44 pV across all three sample rates. Against the independently transcribed
ngspice deck (3 ns ceiling and explicit tolerances over the local transient),
maximum first-close difference was 2.60 ns, maximum individual period
difference 25.9 ns, and maximum continuous extremum difference 0.106 mV.
The maximum direct sampled-voltage difference was 18.4 mV in the faster
discharge case. The wider discharge case also verifies every observed
switch transition brackets its ngspice reference within one sample. That
sampled transition claim is intentionally not made for the narrow case.

## Offline alias experiment (not part of the C99 candidate)

The separate numerical experiment uses exact capacitor-voltage integrals
over each sampling aperture, then applies a unit-DC 513-tap Kaiser FIR at
8× before decimation. Voltages are in V, integrals in V·s. The nominal cutoff
is 0.40 times the output rate and the declared passband is at most 0.30 times
that rate. The symmetric FIR delay is 32 output samples (0.726, 0.667, and
0.333 ms at 44.1, 48, and 96 kHz). Timestamps refer to aperture centers.
An implementation that acquires samples in real time would also have to
account for the half-subinterval aperture support. This lab uses held initial
voltage for negative-time prehistory; it is not a physical startup model.
No switch-state waveform is filtered or qualified.

A [preregistered comparison](evidence/self-sensing-sw-band-preregister.json)
used a separate periodic closed-form voltage oracle with dense phase
sampling. It compared the filtered, sampled output against the contribution
from only below-Nyquist harmonics with the same aperture and FIR transfer.
This measures folded residual, normalized to reference fundamental RMS,
rather than treating attenuated treble as lower alias. Exact interval
averaging without the FIR and a high-cutoff filter of the same delay were
negative controls. Only steady voltage was scored for alias.

The [initial run](evidence/self-sensing-sw-band-initial.json) failed oracle
resolution (4,096 vs 32,768 phase points: up to 235.4 µV in-band coefficient
bound). Refining only the oracle to 32,768 vs 262,144 phase points brought
that bound below 4.02 µV without changing the DUT or the threshold.
The [refined result](evidence/self-sensing-sw-band-refined.json) passed all
nine case/rate combinations. In the original narrow-dwell Dune input,
the box average alone measured −23.37 to −30.35 dBc and the intentional
underfilter −17.03 to −24.22 dBc. The candidate measured −88.07 to −96.83 dBc
at the same rates, a 63.79 dB or larger improvement over interval averaging
alone. These are numerical residuals for these inputs, not hardware or
plug-in measurements.

With the independently obtained, hash-checked original Dune literal:

```sh
PYTHONPATH=. python scripts/check_self_sensing_sw_band.py --dune-literal /path/to/unaltered-dune-literal.cir
PYTHONPATH=tests:. python -m unittest test_native_self_sensing_sw_band
```

No production graph, C99 generator, live audio or plug-in path calls this
experiment. Before any product export, separately qualify bounded streaming
cost and memory, declared startup and actual latency, alias under control
changes, and independent circuit coverage. Gate 8 remains open.
