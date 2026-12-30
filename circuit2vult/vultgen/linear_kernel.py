"""Bounded experimental reduction of grounded-capacitor MNA states."""

from dataclasses import dataclass
from itertools import combinations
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


def _check_model(model):
    g, c, b = model.G, model.C, model.B
    n = g.shape[0] if g.ndim == 2 else 0
    if (not n or g.shape != (n, n) or c.shape != g.shape or b.shape != (n, 1)
            or not all(np.isfinite(m).all() for m in (g, c, b))
            or len(model.input_sources) != 1
            or model.input_sources[0] not in model.voltage_sources):
        raise ValueError("Require finite MNA matrices and one independent voltage input.")
    return n, n-len(model.voltage_sources)


def _node_output(model, output, node_count):
    out = model.node_map.get(output, 0) - 1
    if not 0 <= out < node_count:
        raise ValueError("Output must be a non-ground voltage node.")
    return out


def _eliminate_algebraic(g, b, states, observation):
    algebraic = [i for i in range(g.shape[0]) if i not in states]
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
    observe = observation[states] + observation[algebraic] @ e
    direct = float(observation[algebraic] @ f)
    return geff, beff, observe, direct


def _eliminate(model, output, count):
    """Eliminate the grounded-state algebraic block, preserving a node probe."""
    n, node_count = _check_model(model)
    out = _node_output(model, output, node_count)
    diagonal = np.diag(model.C)
    states = np.flatnonzero(diagonal)
    if (len(states) != count or not np.array_equal(model.C, np.diag(diagonal))
            or np.any(diagonal[states] <= 0) or np.any(states >= node_count)):
        raise ValueError(f"Require exactly {count} grounded capacitor voltage states.")
    observation = np.zeros(n)
    observation[out] = 1.
    return (diagonal[states], *_eliminate_algebraic(model.G, model.B, states, observation))


def _coefficients_ok(values):
    return all(math.isfinite(v) and (v == 0. or 1e-30 <= abs(v) <= 1e6) for v in values)


def reduce_one_grounded_capacitor(model, output):
    """Eliminate algebraic variables, then discretize exactly one capacitor.

    This is an explicit experimental API; it does not admit any new
    netlist/Studio conversion profile.
    """
    return _one_kernel(*_eliminate(model, output, 1))


def _one_kernel(cap, g, b, observe, direct):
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
    return _two_kernel(*_eliminate(model, output, 2))


def _two_kernel(cap, g, b, observe, direct):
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


def reduce_independent_capacitors(model, output, *, probe="node"):
    """Reduce one or two independent original capacitor branch voltages.

    A deterministic incidence-coordinate transform retains the oriented
    capacitor drops as states. Parallel/loop-redundant branches and
    dependent voltage constraints fail closed. Node or capacitor voltage
    probes are reconstructed; this remains an experimental API.
    """
    n, node_count = _check_model(model)
    branches = model.capacitor_branches
    count = len(branches)
    if count not in (1, 2) or len({b.name.casefold() for b in branches}) != count:
        raise ValueError("Require one or two uniquely named capacitor branches.")
    incidence = np.zeros((n, count))
    capacitance = np.array([b.farads for b in branches], dtype=float)
    if not np.isfinite(capacitance).all() or np.any(capacitance <= 0):
        raise ValueError("Require positive finite capacitances.")
    for j, branch in enumerate(branches):
        if (branch.positive == branch.negative or
                not (0 <= branch.positive <= node_count and 0 <= branch.negative <= node_count)):
            raise ValueError("Invalid capacitor branch terminals.")
        for node, sign in ((branch.positive, 1), (branch.negative, -1)):
            if node:
                incidence[node-1, j] += sign
    if not np.array_equal((incidence * capacitance) @ incidence.T, model.C):
        raise ValueError("Capacitor branch evidence does not match the MNA capacitance matrix.")

    # Incidence minors of an independent branch set are unimodular.
    # Complete the state rows with unit rows for unpivoted voltages and
    # all branch-current unknowns. Never derive states from approximate
    # eigendecomposition or silently combine redundant capacitors.
    pivot = next((indices for indices in combinations(range(node_count), count)
                  if abs(round(np.linalg.det(incidence[list(indices)]))) == 1), None)
    if pivot is None:
        raise ValueError("Capacitor branch voltages are dependent or redundant.")
    remainder = [i for i in range(n) if i not in pivot]
    transform = np.vstack((incidence.T, np.eye(n)[remainder]))
    inverse = np.linalg.solve(transform, np.eye(n))
    if not np.array_equal(incidence.T @ inverse, np.eye(n)[:count]):
        raise ValueError("Cannot preserve exact capacitor branch coordinates.")
    transformed_g = inverse.T @ model.G @ inverse
    transformed_b = inverse.T @ model.B
    if probe == "node":
        observation = inverse[_node_output(model, output, node_count)]
    elif probe == "capacitor":
        index = next((i for i, branch in enumerate(branches) if branch.name == output), None)
        if index is None:
            raise ValueError("Unknown capacitor voltage probe.")
        observation = np.eye(n)[index]
    else:
        raise ValueError("Probe must be node or capacitor voltage.")
    effective = _eliminate_algebraic(transformed_g, transformed_b,
                                     np.arange(count), observation)
    return (_one_kernel if count == 1 else _two_kernel)(capacitance, *effective)
