"""Four-node authored ideal fixture with declared moving-terminal overlap charge."""
from dataclasses import dataclass

import numpy as np

from .cmos_dc import _bounded
from .cmos_two_stage_start import IdealStartup, StartHistory, _inverter, _validated, initialize_ideal_start


@dataclass(frozen=True)
class EffectiveOverlap:
    """Effective per-device gate-drain capacitances, in F; no geometry inference."""
    p1_f: float
    n1_f: float
    p2_f: float
    n2_f: float


@dataclass(frozen=True)
class OverlapStartup:
    base: IdealStartup
    overlap: EffectiveOverlap


@dataclass(frozen=True)
class OverlapStep:
    nodes_v: tuple[float, float, float, float]  # STAGE1, OUT, TIMING, INPUT.
    residuals_a: tuple[float, float, float, float]
    charge_c: tuple[float, float, float, float, float]  # Four unknowns, then ground.
    overlap_pairs_c: tuple[tuple[float, float], ...]  # (drain, gate) for P1,N1,P2,N2.
    iterations: int


def _model(f):
    if type(f) is not OverlapStartup or type(f.overlap) is not EffectiveOverlap:
        raise ValueError("Expected explicit four-device moving-terminal overlaps.")
    model = _validated(f.base)
    caps = (f.overlap.p1_f, f.overlap.n1_f, f.overlap.p2_f, f.overlap.n2_f)
    if not all(_bounded(value, 0., 1e-9) for value in caps):
        raise ValueError("Declared effective Cgd must be finite, nonnegative and no larger than 1 nF.")
    return model, caps


def _matrix(f, model, caps):
    ca, cb, cf = f.base.c_stage1_ground_f, f.base.c_output_ground_f, model.c_timing_f
    c1, c2 = caps[0]+caps[1], caps[2]+caps[3]
    return np.array([[ca+c1+c2, -c2, 0., -c1],
                     [-c2, cb+cf+c2, -cf, 0.],
                     [0., -cf, cf, 0.],
                     [-c1, 0., 0., c1]])


def overlap_capacitance_matrix(fixture: OverlapStartup):
    """Return the exact four-node matrix, in farads, for inspection."""
    model, caps = _model(fixture)
    return _matrix(fixture, model, caps)


def initialize_overlap(fixture: OverlapStartup,
                       history: StartHistory) -> tuple[float, float, float, float]:
    _model(fixture)
    a, b, t = initialize_ideal_start(fixture.base, history)
    return a, b, t, t


def step_overlap(fixture: OverlapStartup, previous: tuple[float, float, float, float],
                 step_s: float) -> OverlapStep:
    """Advance a bounded fixed-rail step without clipping or adding a kick."""
    d, caps = _model(fixture)
    if (type(previous) is not tuple or len(previous) != 4 or not _bounded(step_s, 1e-10, 1e-8)):
        raise ValueError("Expected four declared node states and a 0.1–10 ns timestep.")
    def allowed(v):
        return (0. <= v[0] <= d.supply_v and 0. <= v[1] <= d.supply_v
                and -d.supply_v <= v[2] <= 2*d.supply_v
                and -d.supply_v <= v[3] <= 2*d.supply_v)

    if not all(type(x) in (int, float) for x in previous) or not allowed(previous):
        raise ValueError("Expected bounded fixed-rail drains and ideal-gate voltages.")
    m = _matrix(fixture, d, caps)
    cd = m/step_s
    r = 1./d.r_feedback_ohm
    bridge = 1./d.r_bridge_ohm
    old = np.array(previous, dtype=float)
    def residual(v):
        a,b,t,inp = v
        i1,g1,o1 = _inverter(d.p1,d.n1,d.supply_v,inp,a)
        i2,g2,o2 = _inverter(d.p2,d.n2,d.supply_v,a,b)
        feedback = r*(t-a)
        gate_bridge = bridge*(inp-t)
        flow = np.array([i1+feedback,i2,gate_bridge-feedback,-gate_bridge])
        jac = np.array([[o1-r,0.,r,g1], [g2,o2,0.,0.],
                        [r,0.,-r-bridge,bridge], [0.,0.,bridge,-bridge]])
        return cd @ (v-old) - flow, cd-jac

    v = old.copy()
    for iteration in range(14):
        res,jac = residual(v)
        norm = float(np.max(np.abs(res)))
        if norm <= 5e-11:
            da, db, _, di = v-old
            q = tuple(map(float,m @ (v-old)))
            per_device = tuple((float(c*dv),float(-c*dv))
                               for c,dv in zip(caps,(da-di,da-di,db-da,db-da)))
            ground = -fixture.base.c_stage1_ground_f*da -fixture.base.c_output_ground_f*db
            return OverlapStep(tuple(map(float,v)),tuple(map(float,res)),
                               (*q,float(ground)),per_device,iteration)
        try:
            direction = np.linalg.solve(jac,-res)
        except np.linalg.LinAlgError:
            raise ValueError("Singular overlap startup Jacobian.") from None
        for halve in range(10):
            candidate = v+direction/(2**halve)
            if allowed(candidate) and float(np.max(np.abs(residual(candidate)[0]))) < norm:
                v = candidate
                break
        else:
            raise ValueError("Overlap solve left its declared drain domain or stopped converging.")
    raise ValueError("Overlap solve exceeded its bounded iteration budget.")
