# Loaded CMOS inverter, typed offline fixture

`circuit2vult.ideal_cmos_inverter.emit_loaded_cmos(LoadedCMOS(...))`
returns a deterministic, local-only ngspice deck. It accepts numeric
supply/series/load/capacitance values in bounded ranges and a typed
initialization choice. It accepts no SPICE source, paths, or user
directives, starts no process and writes no files. It is not exposed
through Studio, automatic input conversion, or plugin export.

The source is an ideal declared 3 V input drive with one falling and one
rising 1 µs ramp. The symmetric MOS1 channels have source-tied bulk and
fixed geometry and model cards. The driver output sees a 1 kΩ series
resistor, a 2 kΩ load to the 1.5 V reference, and an explicit 2 nF
capacitor to ground. Startup selects either an initially uncharged
external capacitor (UIC) or the solved DC point. The fixture does not
add physical gate charge or infer missing parameters.

The independent reference uses two piecewise triode/saturation channel
laws, solving KCL at the algebraic inverter core by bisection. A separate
fixed 1 ns RK4 integrator advances the capacitor voltage. It matches
both transitions at the declared loaded output, not just high/low
logic. ngspice uses Gear with a maximum 0.5 ns step. The result has
a maximum loaded output error of 2.19 µV in both initialization modes;
the four 1.5 V crossings agree within 0.1 ns. The tests also check the
algebraic core directly at native solver timestamps and differential
output resistance with two loads: about 1055 Ω in each stable state.
Doubling the 2 nF load capacitor or halving the 1 kΩ series resistance
each produces a peak error greater than 0.42 V against the unchanged
reference.

```sh
PYTHONPATH=tests:. python -m unittest test_ideal_cmos_inverter test_mos_level1_bounds test_mos_level1_dynamic
```

This proof is for idealized channels with explicit *external* timing
charge and impedance. The [drain charge gate](mos-level1-dynamic-gate.md)
is separate. A faithful dynamic inverter still requires internal RD/RS,
changing junction depletion, gate overlap and any modeled device charge
with moving terminals, and dynamic feedback. No physical CD4049,
production input acceptance, audio, or full-oscillator claim follows.
