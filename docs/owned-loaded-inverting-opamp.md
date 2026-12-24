# Loaded finite inverting amplifier: authored numeric holdout

This is an authored test of the existing finite-opamp CLI, distinct from the
Sallen–Key and unity follower circuits. It is not a new import family or a
model of a physical amplifier. The
[fixture](../fixtures/owned-opamp/loaded-inverting.cir) defines a 10 kΩ input
resistor and a 22 kΩ feedback resistor from the internal buffer output to
the inverting summing node. The noninverting pin is at return. The observed
OUT is after a separate 1 kΩ resistor, loaded by 68 kΩ in parallel with
22 nF. Feedback senses before that resistor, not at the loaded OUT.

Run `python -m scripts.check_loaded_inverting_opamp`, with the locked Node
dependencies and libngspice installed. It calls the ordinary finite CLI
with `--opamp 80000 280000`, compiles its Vult, and compares the impulse
frequency response at 64 points from 20 Hz to 20 kHz at 48 kHz against
independent ngspice using the corresponding bilinear-mapped frequencies.
The oracle uses literal VCVSs and an open-loop RC pole at 3.5 Hz; the
buffer isolates that pole from the load. A separate algebraic comparator
uses closed-loop gain `-2.2*A(s)/(A(s)+3.2)` times the complex divider
from the series resistor and declared load.

Before the run the agreement limits were <0.001 dB and <0.01°, negative
loaded DC gain, and >5° maximum separation from the ideal infinite-gain
approximation, which retains that explicit divider. The compiled result
was −2.16803 V/V at DC and differed from the independent native SPICE by
2.56 × 10⁻⁸ dB and 2.30 × 10⁻⁷° at worst; the ideal comparison differed
by 1.54 dB and 33.09°. These results qualify this declared linear model and
mapped sample grid only. They do not establish output impedance, slew,
headroom, rails, saturation, plugin behavior or physical-device fidelity.
