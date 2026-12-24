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
