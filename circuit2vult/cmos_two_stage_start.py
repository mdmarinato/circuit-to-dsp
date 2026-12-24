"""Offline implicit step for an intentionally idealized three-state CMOS fixture."""
from dataclasses import dataclass
from enum import Enum

import numpy as np

from .cmos_dc import MOSDC, TwoStageDC, _bounded, solve_two_stage_dc


class StartHistory(Enum):
    OPERATING_POINT = "operating_point"
    ZERO_EXTERNAL_CHARGE = "zero_external_charge_no_op"


@dataclass(frozen=True)
class IdealStartup:
    dc_topology: TwoStageDC
    c_stage1_ground_f: float
    c_output_ground_f: float


@dataclass(frozen=True)
class StartupStep:
    nodes_v: tuple[float, float, float]  # STAGE1, OUT, TIMING; INPUT=TIMING.
    residuals_a: tuple[float, float, float]
    charge_c: tuple[float, float, float, float]  # Transfers at stage1, out, timing, ground.
    iterations: int


def _validated(f):
    if (type(f) is not IdealStartup or type(f.dc_topology) is not TwoStageDC
            or not _bounded(f.c_stage1_ground_f, 1e-11, 1e-8)
            or not _bounded(f.c_output_ground_f, 1e-11, 1e-8)):
        raise ValueError("Expected two explicit stage-to-ground capacitors.")
    d = f.dc_topology
    if (not _bounded(d.supply_v, 2.5, 6.)
            or not _bounded(d.r_feedback_ohm, 100., 1e7)
            or not _bounded(d.r_bridge_ohm, 100., 1e7)
            or not _bounded(d.c_timing_f, 1e-11, 1e-8)):
        raise ValueError("Expected bounded rail, feedback branches and floating capacitance.")
    for m in (d.p1, d.n1, d.p2, d.n2):
        if (type(m) is not MOSDC or not _bounded(m.threshold_v, .2, 2.)
                or not _bounded(m.beta_a_per_v2, 1e-5, .1)
                or not _bounded(m.lambda_per_v, .001, .2)):
            raise ValueError("Expected explicit ideal DC MOS channel magnitudes.")
    return d


def initialize_ideal_start(fixture: IdealStartup, history: StartHistory) -> tuple[float, float, float]:
    d = _validated(fixture)
    if history is StartHistory.ZERO_EXTERNAL_CHARGE:
        return 0., 0., 0.
    if history is StartHistory.OPERATING_POINT:
        op = solve_two_stage_dc(d)
        return op.stage1_v, op.out_v, op.timing_v
    raise ValueError("An explicit zero-charge or operating-point history is required.")


def _channel(m, vgs, vds):
    drive = max(vgs-m.threshold_v, 0.)
    v = min(vds, drive)
    scale = 1. + m.lambda_per_v*vds
    tri = v*(drive-.5*v)
    return (m.beta_a_per_v2*tri*scale,
            m.beta_a_per_v2*v*scale,
            m.beta_a_per_v2*((drive-v)*scale+m.lambda_per_v*tri))


def _inverter(p, n, rail, gate, out):
    iu, gu, du = _channel(p, rail-gate, rail-out)
    idn, gn, dn = _channel(n, gate, out)
    return iu-idn, -gu-gn, -du-dn


def _allowed(d, v):
    # Direct driven gate may be outside the rail: it draws no current in
    # this typed model. Drain nodes may not enter forward diode bias.
    return (0. <= v[0] <= d.supply_v and 0. <= v[1] <= d.supply_v
            and -d.supply_v <= v[2] <= 2*d.supply_v)


def step_ideal_start(fixture: IdealStartup, previous: tuple[float, float, float],
                     step_s: float) -> StartupStep:
    """Solve three coupled charge/voltage equations, or fail without clipping."""
    d = _validated(fixture)
    if (type(previous) is not tuple or len(previous) != 3
            or not all(type(value) is float or type(value) is int for value in previous)
            or not _allowed(d, previous)
            or not _bounded(step_s, 1e-10, 1e-8)):
        raise ValueError("Expected bounded state and an explicit 0.1 to 10 ns timestep.")
    ca, cb, cf = fixture.c_stage1_ground_f, fixture.c_output_ground_f, d.c_timing_f
    gs = 1./d.r_feedback_ohm
    cap = np.array([[ca,0.,0.], [0.,cb+cf,-cf], [0.,-cf,cf]])/step_s
    old = np.array(previous, dtype=float)
    def residual(v):
        a, b, t = v
        i1, g1, o1 = _inverter(d.p1, d.n1, d.supply_v, t, a)
        i2, g2, o2 = _inverter(d.p2, d.n2, d.supply_v, a, b)
        # INPUT=T where its bridge branch meets the unloaded gates; no
        # DC or transient current through Rbridge in this explicit model.
        feed = gs*(t-a)
        flow = np.array([i1+feed, i2, -feed])
        jac = np.array([[o1-gs,0.,g1+gs], [g2,o2,0.], [gs,0.,-gs]])
        return cap @ (v-old) - flow, cap-jac

    v = old.copy()
    for iteration in range(14):
        r, jac = residual(v)
        norm = float(np.max(np.abs(r)))
        if norm <= 5e-11:
            da, db, dt = v-old
            plate = cf*(db-dt)
            return StartupStep(tuple(map(float,v)), tuple(map(float,r)),
                               (float(ca*da), float(cb*db+plate),
                                float(-plate), float(-ca*da-cb*db)), iteration)
        try:
            direction = np.linalg.solve(jac, -r)
        except np.linalg.LinAlgError:
            raise ValueError("Singular startup Jacobian.") from None
        for halve in range(10):
            candidate = v + direction/(2**halve)
            if _allowed(d, candidate) and float(np.max(np.abs(residual(candidate)[0]))) < norm:
                v = candidate
                break
        else:
            raise ValueError("Startup solve left the ideal drain domain or stopped converging.")
    raise ValueError("Startup solve exceeded its bounded iteration budget.")
