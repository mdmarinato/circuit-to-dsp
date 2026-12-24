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
