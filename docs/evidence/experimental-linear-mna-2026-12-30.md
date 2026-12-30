# Experimental R/C/V/G MNA checkpoint

[Circuit2DSP roadmap](../roadmap.md) · [Model code](../../circuit2vult/vultgen/linear.py) · [Regression](../../tests/test_experimental_linear_mna.py)

Base: `492ff027741891aa1c2c967a2754c5c285f768ad` (main, 0.10.1).

The old experimental matrix assembler placed independent voltage-source
coefficients in the input matrix rather than the conductance/constraint
matrix. The grounded-source fixture produced a singular matrix; the
floating/two-source fixture raised an index error. Unsupported independent
current and controlled voltage sources were silently omitted.

The corrected R/C/V/G assembler treats each independent voltage source
as one externally supplied voltage input and one branch-current unknown.
It enforces its signed terminal voltage in the constraint row, and
inserts the same signs in the KCL column. Unsupported stamps and duplicate
source names now fail explicitly. The existing Vult scaffolds are not
qualified by this change.

## Authored differential transconductance fixture

A unity input drives a 2 kΩ / 6 kΩ divider. The ideal VCCS has
transconductance 0.8 mS and senses input minus divider voltage. Its two
output terminals have separate loads: 12 kΩ with 47 nF, and 8 kΩ with
82 nF. It has no device-specific bias, current limiting, noise or rail
behavior. This is neither an LM13700 model nor a complete compressor.

At 20, 100, 500, 1000, 5000 and 20000 Hz, the expected control voltage is
0.75 V and the output phasors are
`±(0.0008/4)/(1/R + j*2*pi*f*C)` for the respective loads.
The independent ngspice deck uses the standard G element. The regression
checks all three complex voltage probes, KCL, a floating source, a
reversed grounded source, and the 48 kHz trapezoidal recurrence over
1,920 samples with a positive step, negative step and zero-input tail.

| Evidence | Observed |
| --- | ---: |
| Largest absolute complex probe difference vs closed form | 2.49e-16 V |
| Largest absolute complex probe difference vs ngspice | 4.95e-9 V |
| Reversed control negative | 4.79 V |
| Zero transconductance negative | 2.39 V |
| Removed negative-load capacitor negative | 1.60 V |

The AC gate uses 1e-7 relative and 2e-8 V absolute tolerance against
ngspice. Each mutated topology must differ by more than 0.1 V.
The discrete recurrence is checked against a separate closed form at
1e-12 V absolute tolerance, not against a physical device.

Run `python -m unittest discover -s tests -p test_experimental_linear_mna.py -v`
from the repository root. Four focused tests passed; the original
revision failed the first three pre-fix tests. No change to supported
Studio input profiles, browser, compiled Vult, plugin, release, or
hardware qualification follows from the result.

Next: qualify an actual bounded device law against independent
measurement data or a pinned permitted vendor model before integrating
a transconductance device into automatic conversion.
