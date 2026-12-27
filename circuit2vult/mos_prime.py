"""Offline bounded source/drain-prime MOS fixture with one gate-drain pair."""
from dataclasses import dataclass

from .cmos_dc import MOSDC, _bounded


@dataclass(frozen=True)
class PrimeFixture:
    vdd_v: float
    channel: MOSDC
    rd_ohm: float
    rs_ohm: float
    external_drain_ohm: float
    external_source_ohm: float
    effective_cgd_f: float


@dataclass(frozen=True)
class PrimeState:
    drain_prime_v: float
    gate_v: float


@dataclass(frozen=True)
class PrimeStep:
    state: PrimeState
    drain_v: float
    source_v: float
    source_prime_v: float
    drain_current_a: float
    source_current_a: float
    gate_current_a: float
    transfer_c: tuple[float, float]  # D-prime then gate.
    residuals_a: tuple[float, float, float, float]  # External D, D-prime, S-prime, external S.


def _validated(f):
    if (type(f) is not PrimeFixture or type(f.channel) is not MOSDC
            or not _bounded(f.vdd_v, 2.5, 6.)
            or not all(_bounded(r,0.,1e4) for r in (f.rd_ohm,f.rs_ohm))
            or not all(_bounded(r,10.,1e4) for r in (f.external_drain_ohm,f.external_source_ohm))
            or not _bounded(f.effective_cgd_f,0.,1e-8)
            or not _bounded(f.channel.threshold_v,.2,2.)
            or not _bounded(f.channel.beta_a_per_v2,1e-5,.1)
            or not _bounded(f.channel.lambda_per_v,0.,.2)):
        raise ValueError("Expected an explicitly bounded ideal source/drain-prime fixture.")


def _channel(m, vgs, vds):
    over = max(vgs-m.threshold_v,0.)
    vd = min(vds,over)
    scale = 1.+m.lambda_per_v*vds
    expr = vd*(over-.5*vd)
    return (m.beta_a_per_v2*expr*scale, m.beta_a_per_v2*vd*scale,
            m.beta_a_per_v2*((over-vd)*scale+m.lambda_per_v*expr))


def _root(lo, hi, law, initial):
    """Find an increasing bracketed residual without extrapolating."""
    a,_ = law(lo)
    b,_ = law(hi)
    if a > 1e-14 or b < -1e-14:
        raise ValueError("Requested step leaves the supported rail or forward-channel domain.")
    x = initial
    for _ in range(48):
        value, slope = law(x)
        if abs(value) <= 1e-14:
            return x
        if value > 0.:
            hi = x
        else:
            lo = x
        candidate = x-value/slope
        x = candidate if lo < candidate < hi else (lo+hi)/2
    raise ValueError("The bounded drain/source solve did not converge.")


def _solve(f, gate, prior=None, step_s=None):
    _validated(f)
    if not _bounded(gate,0.,f.vdd_v):
        raise ValueError("Expected bounded gate voltage.")
    if prior is not None and (type(prior) is not PrimeState
            or not _bounded(prior.drain_prime_v,0.,f.vdd_v) or not _bounded(prior.gate_v,0.,f.vdd_v)
            or not _bounded(step_s,1e-10,1e-8)):
        raise ValueError("Expected a bounded previous state and a 0.1 to 10 ns timestep.")
    rs = f.rs_ohm+f.external_source_ohm
    rd = f.rd_ohm+f.external_drain_ohm
    cap = 0. if prior is None else f.effective_cgd_f
    old_diff = 0. if prior is None else prior.drain_prime_v-prior.gate_v
    inv_dt = 0. if prior is None else 1./step_s

    def source_at(d):
        def law(s):
            i, gm, gds = _channel(f.channel,gate-s,d-s)
            return s/rs-i, 1./rs+gm+gds
        s = _root(0.,d,law,0.)
        i, gm, gds = _channel(f.channel,gate-s,d-s)
        return s, i, gds/(1.+(gm+gds)*rs)

    def drain_law(d):
        _, i, derivative = source_at(d)
        return (i+(d-f.vdd_v)/rd+cap*(d-gate-old_diff)*inv_dt,
                derivative+1./rd+cap*inv_dt)

    d = _root(0.,f.vdd_v,drain_law,f.vdd_v if prior is None else prior.drain_prime_v)
    s, channel_i, _ = source_at(d)
    drain_i, source_i = (f.vdd_v-d)/rd, s/rs
    drain_external = d+f.rd_ohm*drain_i
    source_external = s-f.rs_ohm*source_i
    charge = cap*(d-gate-old_diff)
    gate_i = -charge*inv_dt
    residuals = ((f.vdd_v-drain_external)/f.external_drain_ohm-drain_i,
                 drain_i-channel_i+gate_i, channel_i-source_i,
                 source_i-source_external/f.external_source_ohm)
    if max(map(abs,residuals)) > 2e-13:
        raise RuntimeError("The dual-node MOS solver did not meet its KCL gate.")
    return PrimeStep(PrimeState(d,gate),drain_external,source_external,s,drain_i,source_i,
                     gate_i,(charge,-charge),residuals)


def prime_dc(fixture: PrimeFixture, gate_v: float) -> PrimeStep:
    """Determine the declared DC point; no history, drive, or startup is implied."""
    return _solve(fixture,gate_v)


def step_prime(fixture: PrimeFixture, previous: PrimeState,
               end_gate_v: float, step_s: float) -> PrimeStep:
    """Take one implicit external-load/overlap step without process or files."""
    if type(previous) is not PrimeState:
        raise ValueError("An explicit previous state is required.")
    return _solve(fixture,end_gate_v,previous,step_s)
