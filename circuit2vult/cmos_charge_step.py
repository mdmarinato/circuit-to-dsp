"""Pure offline one-node backward Euler for an explicitly idealized inverter."""
from dataclasses import dataclass

from .cmos_dc import MOSDC, _bounded, _currents
from .junction_charge import ReverseJunction


@dataclass(frozen=True)
class OneNodeInverter:
    supply_v: float
    pmos: MOSDC
    nmos: MOSDC
    load_ohm: float  # Resistive load to the fixed half-supply source.
    load_cap_f: float  # Linear capacitance from output to ground.
    drain_to_ground: ReverseJunction | None
    supply_to_drain: ReverseJunction | None


@dataclass(frozen=True)
class ChargeStep:
    out_v: float
    output_charge_c: float  # Delta of all modeled charge on the output node.
    ground_charge_c: float
    supply_charge_c: float
    conductive_into_output_a: float
    kcl_residual_a: float


def _check(fixture):
    if (type(fixture) is not OneNodeInverter or not _bounded(fixture.supply_v, 2.5, 5.)
            or not _bounded(fixture.load_ohm, 100., 1e5)
            or not _bounded(fixture.load_cap_f, 1e-12, 1e-8)):
        raise ValueError("Expected a bounded one-node inverter and explicit load.")
    for model in (fixture.pmos, fixture.nmos):
        if (type(model) is not MOSDC or not _bounded(model.threshold_v, .2, 2.)
                or not _bounded(model.beta_a_per_v2, 1e-5, .1)
                or not _bounded(model.lambda_per_v, 0., .2)):
            raise ValueError("Expected bounded ideal DC channel magnitudes.")
    for junction in (fixture.drain_to_ground, fixture.supply_to_drain):
        if junction is not None and (type(junction) is not ReverseJunction or junction.c_zero_f > 1e-8):
            raise ValueError("Expected an explicit bounded reverse-only junction or declared absence.")


def _conductive(f, gate, node):
    up, down = _currents(f.pmos, f.nmos, f.supply_v, gate, node)
    return up - down + (.5*f.supply_v - node)/f.load_ohm


def _transfers(f, before, after):
    load = f.load_cap_f * (after - before)
    kn, an = f.drain_to_ground.transfer(before, after) if f.drain_to_ground else (0., 0.)
    kp, ap = (f.supply_to_drain.transfer(f.supply_v - before, f.supply_v - after)
              if f.supply_to_drain else (0., 0.))
    # The PMOS junction's anode, rather than its cathode, is the output.
    return load + kn + ap, -load + an, kp


def _bracket(f, residual):
    lo, hi = 0., f.supply_v
    if residual(lo) > 0. or residual(hi) < 0.:
        raise ValueError("Expected a bracketed in-rail output voltage.")
    for _ in range(55):
        mid = (lo + hi)/2
        at = residual(mid)
        if at == 0.:
            return mid
        if at < 0.:
            lo = mid
        else:
            hi = mid
    return (lo + hi)/2


def initial_output_dc(fixture: OneNodeInverter, gate_v: float) -> float:
    """Assume a solved DC state under a fixed gate and the declared load."""
    _check(fixture)
    if not _bounded(gate_v, 0., fixture.supply_v):
        raise ValueError("Expected an in-rail gate voltage.")
    return _bracket(fixture, lambda node: -_conductive(fixture, gate_v, node))


def step_one_node(fixture: OneNodeInverter, prior_out_v: float,
                  end_gate_v: float, step_s: float) -> ChargeStep:
    """Advance one in-rail output voltage; return charge transfers and KCL."""
    _check(fixture)
    if (not _bounded(prior_out_v, 0., fixture.supply_v)
            or not _bounded(end_gate_v, 0., fixture.supply_v)
            or not _bounded(step_s, 1e-10, 1e-7)):
        raise ValueError("Expected in-rail states and a step between 0.1 and 100 ns.")
    def residual(node):
        out, _, _ = _transfers(fixture, prior_out_v, node)
        return out/step_s - _conductive(fixture, end_gate_v, node)
    v = _bracket(fixture, residual)
    out, ground, supply = _transfers(fixture, prior_out_v, v)
    flow = _conductive(fixture, end_gate_v, v)
    error = out/step_s - flow
    if abs(error) > 1e-10:
        raise RuntimeError("The bounded implicit step did not meet KCL.")
    return ChargeStep(v, out, ground, supply, flow, error)
