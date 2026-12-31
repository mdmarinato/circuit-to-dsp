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
    return n, n-len(model.voltage_sources)-len(model.inductor_branches)


def _node_output(model, output, node_count):
    out = model.node_map.get(output, 0) - 1
    if not 0 <= out < node_count:
        raise ValueError("Output must be a non-ground voltage node.")
    return out


def _equilibrated_algebraic_solve(matrix,rhs):
    """Explicit experimental power-of-two row/column equilibration.

    Solve R*A*D*z=R*rhs, x=D*z. Retain the existing scaled
    condition bound and check backward residual in the original
    equations. Do not silently change the ordinary reduction.
    """
    if (matrix.ndim!=2 or matrix.shape[0]!=matrix.shape[1] or not len(matrix)
            or rhs.ndim!=2 or rhs.shape[0]!=len(matrix)
            or not np.isfinite(matrix).all() or not np.isfinite(rhs).all()):
        raise ValueError("Invalid algebraic equilibration input.")

    def exponents(maxima):
        if np.any(maxima<=0) or not np.isfinite(maxima).all():
            raise ValueError("Algebraic equilibration cannot scale a zero or invalid row/column.")
        exps=-np.rint(np.log2(maxima))
        if np.any(abs(exps)>40):
            raise ValueError("Algebraic equilibration scale exceeds experimental bounds.")
        return exps.astype(int)

    rows=exponents(np.max(abs(matrix),axis=1))
    scaled=np.ldexp(matrix,rows[:,None])
    columns=exponents(np.max(abs(scaled),axis=0))
    scaled=np.ldexp(scaled,columns[None,:])
    if not np.isfinite(scaled).all():
        raise ValueError("Nonfinite equilibrated algebraic block.")
    raw_condition=float(np.linalg.cond(matrix))
    condition=float(np.linalg.cond(scaled))
    if not math.isfinite(condition) or condition>1e10:
        raise ValueError("Equilibrated algebraic block is ill-conditioned or singular.")
    scaled_rhs=np.ldexp(rhs,rows[:,None])
    if not np.isfinite(scaled_rhs).all():
        raise ValueError("Nonfinite scaled algebraic right-hand side.")
    result=np.ldexp(np.linalg.solve(scaled,scaled_rhs),columns[:,None])
    residual=abs(matrix@result-rhs)
    denominator=abs(matrix)@abs(result)+abs(rhs)
    if not all(np.isfinite(v).all() for v in (result,residual,denominator)):
        raise ValueError("Nonfinite algebraic backward residual.")
    normalized=np.divide(residual,denominator,out=np.where(residual==0,0.,np.inf),where=denominator>0)
    worst=float(np.max(normalized))
    bound=64*np.finfo(float).eps
    if not math.isfinite(worst) or worst>bound:
        raise ValueError("Equilibrated solve failed original-equation backward residual.")
    return result,{"method":"power-of-two row-column equilibration",
                   "raw_condition":raw_condition if math.isfinite(raw_condition) else None,
                   "scaled_condition":condition,"condition_limit":1e10,
                   "row_exponents":rows.tolist(),"column_exponents":columns.tolist(),
                   "scale_exponent_limit":40,"componentwise_backward_error":worst,
                   "backward_error_limit":bound}


def _eliminate_algebraic(g, b, states, observation, *, equilibrate=False, diagnostics=None):
    algebraic = [i for i in range(g.shape[0]) if i not in states]
    gaa = g[np.ix_(algebraic, algebraic)]
    try:
        # xa = E * xd + F * input; reject dependent capacitor constraints.
        if equilibrate:
            rhs=np.column_stack((-g[np.ix_(algebraic,states)],b[algebraic,0]))
            solved,evidence=_equilibrated_algebraic_solve(gaa,rhs)
            e,f=solved[:,:-1],solved[:,-1]
            if diagnostics is not None:
                diagnostics.update(evidence)
        else:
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
    if model.inductor_branches:
        raise ValueError("The grounded capacitor API does not accept inductors.")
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
        raise ValueError("Reduced storage state requires positive finite damping.")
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


    def compensated_source(self):
        """Separate experimental delta update with compensated state additions.

        The exact linear update is unchanged. The rounded delta matrix
        must pass the stability guard as well as the ordinary matrix.
        The compensation is a floating-point algorithm, not a proof of
        arbitrary-duration native accuracy.
        """
        a=np.asarray(self.transition,dtype=float)
        _guard_two_state_target(a)
        delta=a-np.eye(2)
        _guard_delta_target(delta)
        if not _coefficients_ok([*delta.ravel(),*self.drive,*self.observe,self.direct]):
            raise ValueError("Compensated state coefficients exceed experimental bounds.")
        b,c,d=self.drive,self.observe,self.direct
        return f"""// Experimental compensated two-state MNA, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem cap_0;
  mem cap_1;
  mem corr_0;
  mem corr_1;
  mem previous_input;
  val sum_input = x + previous_input;
  val delta_0 = ({delta[0,0]:.16e}) * cap_0 + ({delta[0,1]:.16e}) * cap_1 + ({b[0]:.16e}) * sum_input;
  val delta_1 = ({delta[1,0]:.16e}) * cap_0 + ({delta[1,1]:.16e}) * cap_1 + ({b[1]:.16e}) * sum_input;
  val adjust_0 = delta_0 - corr_0;
  val adjust_1 = delta_1 - corr_1;
  val next_0 = cap_0 + adjust_0;
  val next_1 = cap_1 + adjust_1;
  val next_corr_0 = (next_0 - cap_0) - adjust_0;
  val next_corr_1 = (next_1 - cap_1) - adjust_1;
  val y = ({c[0]:.16e}) * next_0 + ({c[1]:.16e}) * next_1 + ({d:.16e}) * x;
  cap_0 = next_0;
  cap_1 = next_1;
  corr_0 = next_corr_0;
  corr_1 = next_corr_1;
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
    _guard_jury_rectangle(a00,a01,a10,a11)


def _guard_delta_target(delta):
    if delta.shape!=(2,2) or not _coefficients_ok(delta.ravel()):
        raise ValueError("Invalid compensated transition coefficients.")
    d00,d01,d10,d11=(_target_bounds(float(v)) for v in delta.ravel())
    # The effective rounded transition is I + delta; retain exact
    # interval arithmetic rather than round the sum to a target float.
    _guard_jury_rectangle(tuple(v+1 for v in d00),d01,d10,tuple(v+1 for v in d11))


def _guard_jury_rectangle(a00,a01,a10,a11):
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
            raise ValueError("Reduced storage states require positive finite damping.")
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
    if model.inductor_branches:
        raise ValueError("The capacitor-only API does not accept inductors.")
    return reduce_independent_storage(model, output, probe=probe)


def reduce_independent_storage(model, output, *, probe="node", equilibrate=False, diagnostics=None):
    """Reduce up to two independent capacitor voltages/inductor currents.

    Inductor currents are already oriented branch coordinates in MNA.
    Capacitor voltage drops are exact incidence coordinates. The
    congruence transform preserves KCL and the original storage matrix.
    This remains an explicit experimental API, not an import profile.
    Equilibration is separately opt-in; the default guard is unchanged.
    """
    n, node_count = _check_model(model)
    capacitors, inductors = model.capacitor_branches, model.inductor_branches
    cap_count = len(capacitors)
    count = cap_count + len(inductors)
    names = [b.name.casefold() for b in (*capacitors, *inductors)]
    if count not in (1, 2) or len(set(names)) != count:
        raise ValueError("Require one or two uniquely named storage branches.")
    incidence = np.zeros((n, cap_count))
    capacitance = np.array([b.farads for b in capacitors], dtype=float)
    inductance = np.array([b.henries for b in inductors], dtype=float)
    storage = np.concatenate((capacitance, inductance))
    if not np.isfinite(storage).all() or np.any(storage <= 0):
        raise ValueError("Require positive finite storage values.")
    for j, branch in enumerate(capacitors):
        if (branch.positive == branch.negative or
                not (0 <= branch.positive <= node_count and 0 <= branch.negative <= node_count)):
            raise ValueError("Invalid capacitor branch terminals.")
        for node, sign in ((branch.positive, 1), (branch.negative, -1)):
            if node:
                incidence[node-1, j] += sign
    expected_matrix = (incidence * capacitance) @ incidence.T
    first_inductor = node_count + len(model.voltage_sources)
    current_rows = [branch.row for branch in inductors]
    if current_rows != list(range(first_inductor, n)):
        raise ValueError("Invalid oriented inductor branch rows.")
    for j, branch in enumerate(inductors):
        if (branch.positive == branch.negative or
                not (0 <= branch.positive <= node_count and 0 <= branch.negative <= node_count)):
            raise ValueError("Invalid inductor branch terminals.")
        # Verify the recorded orientation against the actual MNA stamp.
        expected = np.zeros(n)
        for node, sign in ((branch.positive, 1), (branch.negative, -1)):
            if node:
                expected[node-1] += sign
        if (not np.array_equal(model.G[:, branch.row], expected)
                or not np.array_equal(model.G[branch.row, :], -expected)):
            raise ValueError("Inductor orientation evidence does not match the MNA stamp.")
        expected_matrix[branch.row, branch.row] = inductance[j]
    if not np.array_equal(expected_matrix, model.C):
        raise ValueError("Storage branch evidence does not match the MNA storage matrix.")

    # Incidence minors of an independent capacitor branch set are unimodular.
    pivot = next((indices for indices in combinations(range(node_count), cap_count)
                  if abs(round(np.linalg.det(incidence[list(indices)]))) == 1), None) if cap_count else ()
    if pivot is None:
        raise ValueError("Capacitor branch voltages are dependent or redundant.")
    remainder = [i for i in range(n) if i not in (*pivot, *current_rows)]
    oriented = np.vstack((incidence.T, np.eye(n)[current_rows]))
    transform = np.vstack((oriented, np.eye(n)[remainder]))
    inverse = np.linalg.solve(transform, np.eye(n))
    if not np.array_equal(oriented @ inverse, np.eye(n)[:count]):
        raise ValueError("Cannot preserve exact storage branch coordinates.")
    transformed_g = inverse.T @ model.G @ inverse
    transformed_b = inverse.T @ model.B
    if probe == "node":
        observation = inverse[_node_output(model, output, node_count)]
    elif probe == "voltage_branch":
        # Voltage-defined branch currents are algebraic coordinates, not
        # independent storage. Bind the oriented metadata to the actual
        # KCL column before recovering its eliminated state observation.
        branches=model.voltage_branches
        if ([b.name for b in branches]!=model.voltage_sources
                or [b.row for b in branches]!=list(range(node_count,first_inductor))):
            raise ValueError("Voltage branch ordering evidence differs from MNA.")
        branch=next((b for b in branches if b.name==output),None)
        if branch is None:
            raise ValueError("Unknown voltage branch current probe.")
        if (branch.kind not in {"V","E","O"} or (branch.kind=="V")!=(branch.name in model.input_sources)
                or branch.positive==branch.negative
                or not all(0<=node<=node_count for node in (branch.positive,branch.negative))):
            raise ValueError("Invalid voltage branch terminals or kind.")
        expected=np.zeros(n)
        for node,sign in ((branch.positive,1),(branch.negative,-1)):
            if node:
                expected[node-1]+=sign
        if (not np.array_equal(model.G[:,branch.row],expected)
                or np.any(model.C[:,branch.row]) or np.any(model.C[branch.row,:])):
            raise ValueError("Voltage branch orientation or algebraic evidence differs from MNA.")
        observation=inverse[branch.row]
    elif probe in {"capacitor", "inductor"}:
        branches = capacitors if probe == "capacitor" else inductors
        index = next((i for i, branch in enumerate(branches) if branch.name == output), None)
        if index is None:
            raise ValueError(f"Unknown {probe} branch probe.")
        observation = np.eye(n)[index + (cap_count if probe == "inductor" else 0)]
    else:
        raise ValueError("Probe must be node, capacitor voltage, inductor current or voltage branch current.")
    effective = _eliminate_algebraic(transformed_g, transformed_b,
                                     np.arange(count), observation,
                                     equilibrate=equilibrate,diagnostics=diagnostics)
    return (_one_kernel if count == 1 else _two_kernel)(storage, *effective)


def balance_lc_kernel(model, kernel):
    """Normalize a capacitor voltage and inductor current to voltage-like states.

    The positive power-of-two scale approximates the characteristic
    impedance sqrt(L/C), fixed solely by the physical input. This is a
    similarity transform, not a coefficient fit or a relaxed gate.
    """
    if (not isinstance(kernel, TwoStateKernel) or len(model.capacitor_branches)!=1
            or len(model.inductor_branches)!=1):
        raise ValueError("LC balancing requires exactly one capacitor and one inductor state.")
    cap=model.capacitor_branches[0].farads
    ind=model.inductor_branches[0].henries
    if not math.isfinite(cap) or not math.isfinite(ind) or min(cap,ind)<=0:
        raise ValueError("LC balancing requires positive finite storage values.")
    try:
        exponent=round((math.log2(ind)-math.log2(cap))/2)
        impedance=math.ldexp(1.,exponent)
        if not math.isfinite(impedance) or impedance<=0:
            raise ValueError("LC balance scale is outside the finite range.")
        scales=np.array([1.,impedance])
        with np.errstate(over="raise",divide="raise",invalid="raise"):
            a=np.asarray(kernel.transition)*scales[:,None]/scales[None,:]
            b=np.asarray(kernel.drive)*scales
            c=np.asarray(kernel.observe)/scales
        if (not _coefficients_ok([*a.ravel(),*b,*c,kernel.direct])
                or np.max(np.abs(np.linalg.eigvals(a)))>=1-POLE_MARGIN):
            raise ValueError("Balanced LC coefficient or pole exceeds experimental bounds.")
    except (FloatingPointError,OverflowError,np.linalg.LinAlgError) as exc:
        raise ValueError("Cannot balance LC states within the numerical bounds.") from exc
    _guard_two_state_target(a)
    return (TwoStateKernel(tuple(tuple(map(float,row)) for row in a),tuple(map(float,b)),
                           tuple(map(float,c)),kernel.direct),impedance)
