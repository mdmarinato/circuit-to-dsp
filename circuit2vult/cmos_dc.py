"""Offline DC fixed point for one idealized two-stage CMOS topology.

This is not the accepted-input inspector or a simulator frontend.
It does not use SPICE source, and it does not initialize the transient
zero-charge mode or model intrinsic semiconductor charge.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class MOSDC:
    """Normalized ideal DC channel magnitudes (positive for either polarity)."""
    threshold_v: float
    beta_a_per_v2: float  # Level-1 KP * W/L.
    lambda_per_v: float   # Strictly positive to exclude saturated plateaus.


@dataclass(frozen=True)
class TwoStageDC:
    supply_v: float
    p1: MOSDC
    n1: MOSDC
    p2: MOSDC
    n2: MOSDC
    r_feedback_ohm: float
    r_bridge_ohm: float
    c_timing_f: float


@dataclass(frozen=True)
class OperatingPoint:
    input_v: float
    stage1_v: float
    timing_v: float
    out_v: float
    supply_current_a: float
    external_charge_out_c: float
    external_charge_timing_c: float
    residuals_a: tuple[float, float, float, float]  # INPUT, STAGE1, TIMING, OUT.


def _bounded(value, low, high):
    return type(value) in (float, int) and low <= value <= high and math.isfinite(value)


def _current(mos, drive, drain):
    over = max(drive - mos.threshold_v, 0.)
    drop = min(drain, over)
    return mos.beta_a_per_v2 * drop * (over - .5 * drop) * (1. + mos.lambda_per_v * drain)


def _currents(p, n, supply, gate, output):
    return _current(p, supply - gate, supply - output), _current(n, gate, output)


def _unique_root(currents, supply):
    lo, hi = 0., supply
    at_lo, at_hi = currents(lo), currents(hi)
    if at_lo < 0 or at_hi > 0 or (at_lo == 0 and at_hi == 0):
        raise ValueError("No unique bracketed ideal DC channel balance.")
    if at_lo == 0 or at_hi == 0:
        return lo if at_lo == 0 else hi
    for _ in range(58):
        center = (lo + hi) / 2
        residual = currents(center)
        if residual == 0:
            return center
        if residual > 0:
            lo = center
        else:
            hi = center
    return (lo + hi) / 2


def solve_two_stage_dc(fixture: TwoStageDC) -> OperatingPoint:
    """Solve rail-bounded no-load DC KCL for the fixed two-stage topology.

    Each MOS is source/body tied, gate current is zero, and external
    R1=STAGE1–TIMING, R2=INPUT–TIMING, C=OUT–TIMING. Thus both
    resistors carry zero DC current and the first gate equals its drain.
    """
    if (type(fixture) is not TwoStageDC or not _bounded(fixture.supply_v, 2.5, 6.)
            or not _bounded(fixture.r_feedback_ohm, 1., 1e7)
            or not _bounded(fixture.r_bridge_ohm, 1., 1e7)
            or not _bounded(fixture.c_timing_f, 1e-13, 1e-5)):
        raise ValueError("Expected a bounded explicitly ideal unloaded DC fixture.")
    supply = fixture.supply_v
    p1, n1, p2, n2 = fixture.p1, fixture.n1, fixture.p2, fixture.n2
    for p, n in ((p1, n1), (p2, n2)):
        for mos in (p, n):
            if (type(mos) is not MOSDC or not _bounded(mos.threshold_v, .2, 2.)
                    or not _bounded(mos.beta_a_per_v2, 1e-5, .1)
                    or not _bounded(mos.lambda_per_v, .001, .2)):
                raise ValueError("Expected positive finite MOSDC threshold, beta and lambda magnitudes.")
        if p.threshold_v + n.threshold_v >= supply:
            raise ValueError("Model has a both-off interval; a unique DC result is not guaranteed.")

    def diff(currents):
        p, n = currents
        return p - n

    stage1 = _unique_root(lambda v: diff(_currents(p1, n1, supply, v, v)), supply)
    out = _unique_root(lambda v: diff(_currents(p2, n2, supply, stage1, v)), supply)
    up1, down1 = _currents(p1, n1, supply, stage1, stage1)
    up2, down2 = _currents(p2, n2, supply, stage1, out)
    charge = fixture.c_timing_f * (out - stage1)
    # Passive branches are zero in DC, authenticated by the open capacitor
    # and no gate current. Charge below is only for the external capacitor.
    return OperatingPoint(stage1, stage1, stage1, out, up1 + up2,
                          charge, -charge, (0., up1 - down1, 0., up2 - down2))
