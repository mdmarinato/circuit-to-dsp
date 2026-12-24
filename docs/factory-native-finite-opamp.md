# Native KiCad finite-amplifier qualification

The authored [Sallen–Key schematic](../fixtures/kicad/sallen_key.kicad_sch)
declares a three-pin ideal amplifier symbol. The **local CLI** can apply a
separately chosen, one-pole small-signal model to that graph. The values in
this example are explicit test assumptions, not hardware values read
from KiCad or a device identity.

With KiCad CLI, libngspice, the project's Python dependencies and the
locked Node packages installed:

```sh
python -m circuit2vult.circuit2vult fixtures/kicad/sallen_key.kicad_sch \
  --reference examples/sallen_key.cir --opamp 100000 1000000 \
  --out build/finite-sallen-key
python -m unittest discover -s tests -p test_native_finite_opamp.py -v
```

The export reports the input hash, native numbered pin contacts, 100,000
V/V open-loop gain, 1 MHz gain-bandwidth and a 10 Hz pole. The original
schematic and same-source KiCad XML produce byte-identical Vult in this
test. An independently written VCVS/RC SPICE deck checks the compiled
48 kHz export at 64 bilinear-mapped frequencies. A 100 kHz
gain-bandwidth comparator fails that match, and swapped feedback or
a physical part name on the explicit ideal symbol does not produce a bundle.

This is not a Studio upload feature for finite amplifier settings, a
general device-model importer, a TL072/LM741 model, or hardware validation.
It does not model slew, saturation, rail behavior, noise or output impedance.

## Owned loaded unity follower

The authored [XML fixture and independent SPICE comparator](../tests/test_native_loaded_follower.py)
qualify a single buffered channel through the same finite-model CLI
implementation. The unity feedback senses the buffer output, before a
1 kΩ series resistor. The declared output is after that resistor, with
a fixed 100 kΩ shunt load to return. The nominal low-frequency divider is
100/101, multiplied by the finite amplifier's closed-loop response.
The net labels are electrical observation points, not connector models.

An independent VCVS/RC deck checks the compiled Vult at 64 frequencies
(20 Hz–20 kHz, bilinear mapping at 48 kHz). Moving the oracle's feedback
sense to the loaded output changes the result by about 0.086 dB and is
not equivalent. This is an authored electrical fixture, not a copy,
conversion or hardware qualification of the BMC037 source bank.

A declared stock passive connector marker is refused in the active graph:
that marker profile accepts only literal passive R/L/C networks. No
plugged/unplugged change, switched jack, normalling or physical amplifier
is inferred. The fixed load is an explicit resistor in the authored
fixture, not an attribute of the port.

### Authored switched-jack state bench (numeric only)

Run `python -m unittest discover -s tests -p test_authored_switched_jack.py -v`.
The owned circuit declares a 1 kΩ series resistor and reciprocal contacts from
the common tip to a normal 100 kΩ load or an inserted 10 kΩ load. Only one
contact is on in either state. Positive control-to-return polarity closes the
declared contact; a reversed differential does not. Each fixed state is
represented by literal 1 mΩ / 1 TΩ contact resistances in the independent
ngspice AC deck, not by an inferred connector or a dynamic switch model.

At 20 Hz, the tip is approximately 0.99009 V/V when normal and 0.90908
V/V when inserted with feedback sensing before the series resistor.
Sensing after that resistor gives approximately 0.99999 V/V in both states.
Independent closed-form KCL checks buffer, tip and both throw voltages at
20 Hz, 1 kHz and 20 kHz. Reversed control, both-open contacts and the wrong
inserted load are distinguishable. The both-open negative is near floating
but retains finite modeled off-state leakage.

No physical contact layout, unplugging transient, native switch projection,
or relationship to the actual BMC037 circuit is claimed. The tested states
do not change the production import/export boundary.

The [owned contact transient](../tests/test_authored_switched_jack_transient.py)
adds an explicit 100 nF capacitor across the 100 kΩ load at the tip. It drives
a one-volt stiff source through 1 kΩ and a single SW contact with 1 mΩ on
resistance and 1 TΩ off resistance. The test separates the control ramp
from evidence of electrical contact: the current-related voltage at the
common node flips near 1.06 ms (control rises through 0.6 V) and near 5.06 ms
(control falls through 0.4 V), within 2 µs. The tip voltage does not jump at
either transition; the independently solved RC response is checked at eight
times across both transitions. Reversed control and a 10 kΩ substituted load
both fail to produce the declared response.

In a separate minimal two-resistor reproduction on libngspice 44.2, direct
`.op` and `.tran` showed correct on/off contact voltages (about 0.990099 V and
100 nV for a 1 V input), while direct `.ac` and the project AC helper both
returned the off-state gain even with a 1 V DC input bias and a 1 V control
bias. This is an observed behavior of that simulator setup, not a generalized
statement about AC or a Circuit2DSP defect. The fixed-state resistor AC checks
above remain a separate qualification. This transient is not a physical
insertion model, contact bounce prediction, native import path or BMC037
bench validation.

### Opt-in owned contact probe

Run `python -m circuit2vult.owned_jack fixtures/owned-jack/loaded-contact.json`
to evaluate the same authored transient from an explicit declaration.
The declaration names distinct source, common, tip and return terminals;
requires the common-to-tip contact's removed/inserted states, a single
ordered insertion/removal pair, load and leakage values, and sample times.
The initial state is the removed DC equilibrium. JSON output records the
input hash, declared state and computed tip voltage, common voltage and
contact current. The state switches at the declared instant; the capacitor
voltage remains continuous. The CLI does not infer event times from a SPICE
control or model a physical plug transition.

A subprocess CLI test compares both computed node voltages against an
independently simulated ngspice voltage-controlled-switch transient. The
fixture is not a jack pin legend, a circuit importer, or a DSP exporter.
The production converter on both HTTP mounts still refuses the declaration
without a download. Actual BMC037 conversion and physical qualification
would require its confirmed pinout, jack states, load and a measured
reference; this owned probe does not close those gates.

Use the same offline declaration to generate and run a fixed-grid C99
numeric executable, separately from the default JSON solver:

```sh
python -m circuit2vult.owned_jack fixtures/owned-jack/loaded-contact.json \
  --c99-rate 500000 > owned-jack.c
cc -std=c99 -pedantic -O2 owned-jack.c -o owned-jack
./owned-jack
```

The executable emits CSV rows in this order: time in seconds, closed (0/1),
tip volts, common volts, contact current in amperes. It bakes fixed-rate
coefficients, starts from removed DC equilibrium, and can run twice in the
same process with `--repeat` to check reset. At an event, the state is
right-continuous and the sampled capacitor voltage remains continuous.
Each event and probe must lie on the chosen grid; the source fixture lies
on the 500 kHz numeric grid, not 48 kHz. The generator rejects off-grid
times instead of rounding switching edges. This is not a 500 kHz audio
render, a model of a physical jack or an export in Studio.

## Native symbol declaration boundary

An explicit KiCad library declaration for an active IdealOpAmp must contain
exactly its modeled three contacts (output, inverting input, non-inverting
input). Extra terminals, including disconnected supply pins, or conflicting
declarations are not approximated as the supplied ideal model. The native
graph still shows topology and the reason, but no inferred netlist is offered.
Older typed XML can omit the library declaration only if its net contacts
still independently identify all three documented roles. An unused,
differently qualified library symbol does not affect the modeled part.
