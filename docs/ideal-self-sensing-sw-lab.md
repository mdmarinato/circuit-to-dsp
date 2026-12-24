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
