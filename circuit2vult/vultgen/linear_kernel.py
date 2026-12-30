"""Bounded experimental reduction of grounded-capacitor MNA states."""

from dataclasses import dataclass
import math

import numpy as np

from circuit2dsp.second_order import _target_bounds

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


def _eliminate(model, output, count):
    """Eliminate the algebraic block; retain direct voltage observation."""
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
    if (len(states) != count or not np.array_equal(c, np.diag(diagonal))
            or np.any(diagonal[states] <= 0) or np.any(states >= node_count)):
        raise ValueError(f"Require exactly {count} grounded capacitor voltage states.")
    algebraic = [i for i in range(n) if i not in states]
    gaa = g[np.ix_(algebraic, algebraic)]
    try:
        # xa = E * xd + F * input; reject dependent capacitor constraints.
        if np.linalg.cond(gaa) > 1e10:
            raise ValueError("Algebraic MNA block is ill-conditioned or singular.")
        e = np.linalg.solve(gaa, -g[np.ix_(algebraic, states)])
        f = np.linalg.solve(gaa, b[algebraic, 0])
    except np.linalg.LinAlgError as exc:
        raise ValueError("Cannot eliminate algebraic MNA variables.") from exc
    gda = g[np.ix_(states, algebraic)]
    geff = g[np.ix_(states, states)] + gda @ e
    beff = b[states, 0] - gda @ f
    if out in states:
        observe, direct = np.asarray(states == out, dtype=float), 0.
    else:
        observe, direct = e[algebraic.index(out)], float(f[algebraic.index(out)])
    return diagonal[states], geff, beff, observe, direct


def _coefficients_ok(values):
    return all(math.isfinite(v) and (v == 0. or 1e-30 <= abs(v) <= 1e6) for v in values)


def reduce_one_grounded_capacitor(model, output):
    """Eliminate algebraic variables, then discretize exactly one capacitor.

    This is an explicit experimental API; it does not admit any new
    netlist/Studio conversion profile.
    """
    cap, g, b, observe, direct = _eliminate(model, output, 1)
    geff, beff = float(g[0, 0]), float(b[0])
    if not math.isfinite(geff) or geff <= 0 or not math.isfinite(beff):
        raise ValueError("Reduced capacitor requires positive finite damping.")
    factor = float(cap[0] * SAMPLE_RATE)
    denominator = factor + geff / 2
    if not math.isfinite(denominator) or denominator <= 0:
        raise ValueError("Nonfinite trapezoidal denominator.")
    pole = (factor - geff / 2) / denominator
    drive = (beff / 2) / denominator
    values = (pole, drive, float(observe[0]), direct)
    if not _coefficients_ok(values) or abs(pole) >= 1 - POLE_MARGIN:
        raise ValueError("Reduced coefficient or pole exceeds the experimental numerical bounds.")
    return OnePoleKernel(*values)


@dataclass(frozen=True)
class TwoStateKernel:
    transition: tuple
    drive: tuple
    observe: tuple
    direct: float

    def source(self):
        a, b = self.transition, self.drive
        c, d = self.observe, self.direct
        return f"""// Experimental two-state MNA reduction, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem cap_0;
  mem cap_1;
  mem previous_input;
  val sum_input = x + previous_input;
  val next_0 = ({a[0][0]:.16e}) * cap_0 + ({a[0][1]:.16e}) * cap_1 + ({b[0]:.16e}) * sum_input;
  val next_1 = ({a[1][0]:.16e}) * cap_0 + ({a[1][1]:.16e}) * cap_1 + ({b[1]:.16e}) * sum_input;
  val y = ({c[0]:.16e}) * next_0 + ({c[1]:.16e}) * next_1 + ({d:.16e}) * x;
  cap_0 = next_0;
  cap_1 = next_1;
  previous_input = x;
  return y;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""


def _guard_two_state_target(a):
    """Exact interval Jury guard for the entire rounded 2 by 2 coefficient box."""
    if a.shape != (2, 2) or not _coefficients_ok(a.ravel()):
        raise ValueError("Invalid two-state transition coefficients.")
    a00, a01, a10, a11 = (_target_bounds(float(v)) for v in a.ravel())

    def product(x, y):
        values = [left * right for left in x for right in y]
        return min(values), max(values)

    diagonal, cross = product(a00, a11), product(a01, a10)
    det_low, det_high = diagonal[0] - cross[1], diagonal[1] - cross[0]
    trace_low, trace_high = a00[0] + a11[0], a00[1] + a11[1]
    if not (-1 < det_low and det_high < 1 and
            1 - trace_high + det_low > 0 and 1 + trace_low + det_low > 0):
        raise ValueError("Two-state stability is not guaranteed after target coefficient rounding.")


def reduce_two_grounded_capacitors(model, output):
    """Generate a bounded experimental two-state kernel, never a Studio profile."""
    cap, g, b, observe, direct = _eliminate(model, output, 2)
    try:
        damping = np.linalg.eigvals(g / cap[:, None])
        if not np.isfinite(damping).all() or np.any(damping.real <= 0):
            raise ValueError("Reduced capacitors require positive finite damping.")
        lhs = np.diag(cap * SAMPLE_RATE) + g / 2
        if not np.isfinite(lhs).all() or np.linalg.cond(lhs) > 1e10:
            raise ValueError("Ill-conditioned two-state trapezoidal solve.")
        a = np.linalg.solve(lhs, np.diag(cap * SAMPLE_RATE) - g / 2)
        drive = np.linalg.solve(lhs, b / 2)
        if (not _coefficients_ok([*a.ravel(), *drive, *observe, direct])
                or np.max(np.abs(np.linalg.eigvals(a))) >= 1 - POLE_MARGIN):
            raise ValueError("Two-state coefficient or pole exceeds experimental bounds.")
    except (np.linalg.LinAlgError, FloatingPointError) as exc:
        raise ValueError("Cannot solve the two-state reduction reliably.") from exc
    _guard_two_state_target(a)
    return TwoStateKernel(tuple(tuple(map(float, row)) for row in a), tuple(map(float, drive)),
                          tuple(map(float, observe)), direct)
