"""Check a reverse-biased NMOS drain-charge and resistance slice (offline)."""
import unittest

import numpy as np

from test_mos_level1_bounds import run_owned_spice


DECK = """Owned MOS1 reverse-junction and gate overlap test
VSTEP rail 0 2.5
REXT rail drain 7000
VG gate 0 0
M1 drain gate 0 0 ND W=80u L=40u
.model ND NMOS (LEVEL=1 VTO=.8 KP=.002 RD=3000 IS=1e-30
+ PB=.8 MJ=.46 CBD=200p CGDO=500n)
.temp 27
.options TNOM=27 METHOD=gear RELTOL=1e-8 ABSTOL=1e-12
.tran 2n 8u 0 2n UIC
.end
"""
SAMPLE_TIMES = np.arange(1, 801) * 1e-8


def authored_reference():
    """Independent scalar RC ODE with nonlinear reverse-junction charge."""
    # No use of the deck, model parser, SPICE response, or compiler output.
    # RD is added to the external resistor because this owned device has
    # no channel/body conduction and no other dynamic path.
    def slope(v):
        capacitance = 200e-12 / (1 + v / .8)**.46 + 40e-12
        return (2.5 - v) / (10000 * capacitance)

    vd = 0.
    dt = 5e-10
    inner_drain = []
    for _ in SAMPLE_TIMES:
        for _ in range(20):
            a = slope(vd)
            b = slope(vd + dt * a * .5)
            c = slope(vd + dt * b * .5)
            d = slope(vd + dt * c)
            vd += dt * (a + 2*b + 2*c + d) / 6
        inner_drain.append(vd)
    inner_drain = np.asarray(inner_drain)
    current = (2.5 - inner_drain) / 10000
    outer_drain = 2.5 - 7000 * current
    gate_current = 40e-12 * slope(inner_drain)
    return outer_drain, gate_current


def measure(deck):
    times, outer, feed_supply, gate = run_owned_spice(deck, "v(drain) i(VSTEP) i(VG)")
    if (times[0] > SAMPLE_TIMES[0] or times[-1] < 7.99999e-6 or not np.all(np.diff(times) > 0)
            or any(not np.isfinite(v).all() for v in (times, outer, feed_supply, gate))):
        raise AssertionError("Expected finite ordered numeric traces through 8 µs.")
    # This also checks i(VSTEP) follows the external voltage probe. Do not
    # assume MOS simulator internal node names or source current signs.
    np.testing.assert_allclose(-feed_supply, (2.5 - outer) / 7000, atol=1e-11, rtol=2e-7)
    return np.interp(SAMPLE_TIMES, times, outer), np.interp(SAMPLE_TIMES, times, gate)


class MOSLevel1Dynamic(unittest.TestCase):
    def test_nonlinear_junction_charge_overlap_and_drain_resistance(self):
        wanted_v, wanted_gate = authored_reference()
        for name, deck in (
                ("nominal", DECK),
                ("drop CBD", DECK.replace("CBD=200p ", "")),
                ("wrong width", DECK.replace("W=80u", "W=40u")),
                ("drop CGDO", DECK.replace("CGDO=500n", "CGDO=0")),
                ("wrong RD", DECK.replace("RD=3000", "RD=1500")),
        ):
            with self.subTest(variant=name):
                v, gate = measure(deck)
                voltage_error = float(np.max(np.abs(v - wanted_v)))
                current_error = float(np.max(np.abs(gate - wanted_gate)))
                if name == "nominal":
                    self.assertLess(voltage_error, 2e-4, (voltage_error, current_error))
                    self.assertLess(current_error, 8e-8, (voltage_error, current_error))
                else:
                    self.assertGreater(voltage_error, 1e-2, (voltage_error, current_error))
