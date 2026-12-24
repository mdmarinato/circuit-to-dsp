"""Offline two-node linear RC step with an explicitly floating capacitor."""
from dataclasses import dataclass

from .cmos_dc import _bounded


@dataclass(frozen=True)
class FloatingRC:
    drive_a_ohm: float
    drive_b_ohm: float
    bridge_ohm: float
    c_a_ground_f: float
    c_b_ground_f: float
    c_a_b_f: float  # Capacitor with terminals at the two unknowns (A, B).


@dataclass(frozen=True)
class FloatingStep:
    nodes_v: tuple[float, float]
    node_charge_c: tuple[float, float, float]  # A, B, ground.
    floating_charge_c: tuple[float, float]    # A and B plates only.
    conductive_into_nodes_a: tuple[float, float]
    residuals_a: tuple[float, float]


def _check(f):
    if (type(f) is not FloatingRC
            or not all(_bounded(r, 1., 1e7) for r in (f.drive_a_ohm, f.drive_b_ohm, f.bridge_ohm))
            or not all(_bounded(c, 0., 1e-6) for c in (f.c_a_ground_f, f.c_b_ground_f, f.c_a_b_f))
            or f.c_a_ground_f + f.c_b_ground_f + f.c_a_b_f <= 0.):
        raise ValueError("Expected bounded two-node R/C elements and explicit capacitances.")


def _voltages(values):
    if type(values) is not tuple or len(values) != 2 or not all(_bounded(v, -24., 24.) for v in values):
        raise ValueError("Expected a bounded pair of terminal voltages.")
    return values


def capacitance_matrix(fixture: FloatingRC) -> tuple[tuple[float, float], tuple[float, float]]:
    """Return the A/B capacitance stamp, in farads."""
    _check(fixture)
    a, b, ab = fixture.c_a_ground_f, fixture.c_b_ground_f, fixture.c_a_b_f
    return ((a+ab, -ab), (-ab, b+ab))


def _spd_pair(diag_a, diag_b, link, rhs_a, rhs_b):
    # Matrix is [[diag_a+link, -link],[-link,diag_b+link]].
    # The expanded determinant avoids cancellation if the link dominates.
    det = diag_a*diag_b + link*(diag_a+diag_b)
    return (((diag_b+link)*rhs_a + link*rhs_b)/det,
            (link*rhs_a + (diag_a+link)*rhs_b)/det)


def initial_nodes_dc(fixture: FloatingRC, drives_v: tuple[float, float]) -> tuple[float, float]:
    """Solve the resistor-only DC point without choosing startup history."""
    _check(fixture)
    va, vb = _voltages(drives_v)
    ga, gb, bridge = 1./fixture.drive_a_ohm, 1./fixture.drive_b_ohm, 1./fixture.bridge_ohm
    return _spd_pair(ga, gb, bridge, ga*va, gb*vb)


def step_floating_cap(fixture: FloatingRC, prior_nodes_v: tuple[float, float],
                      end_drives_v: tuple[float, float], step_s: float) -> FloatingStep:
    """Apply one backward-Euler step, conserving plate and node charge."""
    _check(fixture)
    va, vb = _voltages(prior_nodes_v)
    drive_a, drive_b = _voltages(end_drives_v)
    if not _bounded(step_s, 1e-12, 1e-3):
        raise ValueError("Expected an explicit step between 1 ps and 1 ms.")
    f = fixture
    ga, gb, bridge = 1./f.drive_a_ohm, 1./f.drive_b_ohm, 1./f.bridge_ohm

    def conductive(a, b):
        bridge_into_a = bridge*(b-a)
        return ga*(drive_a-a)+bridge_into_a, gb*(drive_b-b)-bridge_into_a

    prev_a, prev_b = conductive(va, vb)
    # (C + dt*G) * delta = dt * I_into_nodes at the prior node voltages.
    da, db = _spd_pair(f.c_a_ground_f+step_s*ga, f.c_b_ground_f+step_s*gb,
                       f.c_a_b_f+step_s*bridge, step_s*prev_a, step_s*prev_b)
    new = _voltages((va+da, vb+db))
    # Report charge for the representable returned state, not a sub-ULP
    # movement the caller cannot carry into its next step.
    da, db = new[0]-va, new[1]-vb
    ca_to_gnd, cb_to_gnd, plate = f.c_a_ground_f*da, f.c_b_ground_f*db, f.c_a_b_f*(da-db)
    charges = (ca_to_gnd+plate, cb_to_gnd-plate, -ca_to_gnd-cb_to_gnd)
    flow = conductive(*new)
    residuals = (charges[0]/step_s-flow[0], charges[1]/step_s-flow[1])
    if max(map(abs, residuals)) > 1e-10:
        raise RuntimeError("The bounded implicit two-node step did not meet KCL.")
    return FloatingStep(new, charges, (plate, -plate), flow, residuals)
