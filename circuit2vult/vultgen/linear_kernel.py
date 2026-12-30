"""Bounded experimental reduction of one grounded-capacitor MNA state."""

from dataclasses import dataclass
import math

import numpy as np

SAMPLE_RATE = 48_000
# Conservative policy for this experimental scalar kernel, not a general
# finite-precision proof or a hardware accuracy guarantee.
POLE_MARGIN = 1e-4


@dataclass(frozen=True)
class OnePoleKernel:
    pole: float
    drive: float
    observe: float
    direct: float

    def source(self):
        return f"""// Experimental one-pole MNA reduction, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem cap_state;
  mem previous_input;
  val next_state = ({self.pole:.16e}) * cap_state + ({self.drive:.16e}) * (x + previous_input);
  val y = ({self.observe:.16e}) * next_state + ({self.direct:.16e}) * x;
  cap_state = next_state;
  previous_input = x;
  return y;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""


def reduce_one_grounded_capacitor(model, output):
    """Eliminate algebraic variables, then discretize exactly one capacitor.

    One independent voltage input and one positive ground-referenced
    capacitance are required. This is an explicit experimental API; it
    does not admit any new netlist/Studio conversion profile.
    """
    g, c, b = model.G, model.C, model.B
    n = g.shape[0] if g.ndim == 2 else 0
    if (not n or g.shape != (n, n) or c.shape != g.shape or b.shape != (n, 1)
            or not all(np.isfinite(m).all() for m in (g, c, b))
            or len(model.input_sources) != 1
            or model.input_sources[0] not in model.voltage_sources):
        raise ValueError("Require finite MNA matrices and one independent voltage input.")
    node_count = n - len(model.voltage_sources)
    out = model.node_map.get(output, 0) - 1
    if not 0 <= out < node_count:
        raise ValueError("Output must be a non-ground voltage node.")
    diagonal = np.diag(c)
    states = np.flatnonzero(diagonal)
    if (len(states) != 1 or not np.array_equal(c, np.diag(diagonal))
            or diagonal[states[0]] <= 0 or states[0] >= node_count):
        raise ValueError("Require exactly one grounded capacitor voltage state.")
    state = int(states[0])
    algebraic = [i for i in range(n) if i != state]
    gaa = g[np.ix_(algebraic, algebraic)]
    try:
        # xa = e * x_state + f * input. This fails if, for example, a
        # voltage constraint directly determines the capacitor voltage.
        if np.linalg.cond(gaa) > 1e10:
            raise ValueError("Algebraic MNA block is ill-conditioned or singular.")
        e = np.linalg.solve(gaa, -g[algebraic, state])
        f = np.linalg.solve(gaa, b[algebraic, 0])
    except np.linalg.LinAlgError as exc:
        raise ValueError("Cannot eliminate algebraic MNA variables.") from exc

    geff = float(g[state, state] + g[state, algebraic] @ e)
    beff = float(b[state, 0] - g[state, algebraic] @ f)
    if not math.isfinite(geff) or geff <= 0 or not math.isfinite(beff):
        raise ValueError("Reduced capacitor requires positive finite damping.")
    factor = float(diagonal[state] * SAMPLE_RATE)
    denominator = factor + geff / 2
    if not math.isfinite(denominator) or denominator <= 0:
        raise ValueError("Nonfinite trapezoidal denominator.")
    pole = (factor - geff / 2) / denominator
    drive = (beff / 2) / denominator
    observe, direct = (1., 0.) if out == state else (float(e[algebraic.index(out)]),
                                                    float(f[algebraic.index(out)]))
    values = (pole, drive, observe, direct)
    if (not all(math.isfinite(v) and (v == 0. or 1e-30 <= abs(v) <= 1e6) for v in values)
            or abs(pole) >= 1 - POLE_MARGIN):
        raise ValueError("Reduced coefficient or pole exceeds the experimental numerical bounds.")
    return OnePoleKernel(*values)
