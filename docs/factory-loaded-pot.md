# Fixed, loaded potentiometer example

The authored [quarter-position netlist](../fixtures/factory/loaded-pot-quarter.cir)
models a linear 100 kΩ track, a 1 kΩ source resistance, and a 33 kΩ load.
The input `in` is the ideal source **before** its series resistor. The
wiper is the output `out`; `0` is both the track and load return.

Measuring position `p` from the grounded end gives an upper segment
`(1 - p) · Rt` and a lower segment `p · Rt`. The load is across the
lower segment, so define `Z = (p · Rt) · RL / (p · Rt + RL)`. The ratio
from the declared input is `Z / (Rs + (1 - p) · Rt + Z)`. Without the
load, but keeping source resistance, the ratio would be
`p · Rt / (Rs + Rt)`, not exactly `p`.

| Position | Ideal no load and zero source impedance | Loaded ratio |
| --- | ---: | ---: |
| 0% | 0 | 0 |
| 25% | .25 | .157653 |
| 50% | .50 | .280469 |
| 75% | .75 | .468484 |
| 100% | 1 | .961258 |

Zero-length track segments are shorts, not positive resistors. At 100%
the source resistor goes straight to the wiper and the full track is in
parallel with the load. At 0% the wiper is **the ground node**: the
reference yields silence, but the generic resistor graph does not export
a distinct OUT for that case. Do not substitute an epsilon resistance and
call it an exact endpoint.

Run the fixture-only check with NumPy, libngspice, a C++ compiler and the
repo's Vult dependency installed:

```sh
python scripts/check_loaded_pot.py
```

The original quarter-position example is also valid Studio text input.
The other positions are separate fixed circuits, not a live knob or a
three-terminal component importer. The verification compares the analytic
ratio and literal independent ngspice decks at 20 Hz, 1 kHz, and 20 kHz,
compiles each Vult case with a distinct output, and checks the unit impulse.
Unloaded and reversed-wiper controls must disagree measurably with the
loaded quarter-position case. These are ideal resistor results, not
potentiometer taper, parasitic, hardware, or third-party circuit claims.
