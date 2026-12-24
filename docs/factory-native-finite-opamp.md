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
