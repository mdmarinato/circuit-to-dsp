"""Offline-only numerical evidence for an owned, explicitly bounded MOS1 core."""

import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.spice_runtime import load_spice


def run_owned_spice(deck, vector):
    """Execute only literal decks authored in this test. This is not an adapter."""
    spice = load_spice()
    spice.ngSpice_Init(*([None] * 7))

    def command(cmd):
        if spice.ngSpice_Command(cmd.encode("ascii")):
            raise RuntimeError(f"ngspice test command failed: {cmd}")

    with TemporaryDirectory() as directory:
        circuit, data = Path(directory) / "source.cir", Path(directory) / "result.txt"
        circuit.write_text(deck)
        command(f"source {circuit}")
        try:
            command("run")
            command("set wr_singlescale")
            command(f"wrdata {data} {vector}")
            return np.loadtxt(data).T
        finally:
            command("unset wr_singlescale")
            command("destroy all")
            command("remcirc")


def owned_static_core(vg, vd, vb):
    # Valid only with source at 0 V, reverse-biased junctions, no parasitics,
    # static 27 C, this fixture's NMOS model, and positive drain bias.
    threshold = .8 + .35 * (math.sqrt(.7 - vb) - math.sqrt(.7))
    overdrive = np.maximum(vg - threshold, 0)
    drop = np.minimum(vd, overdrive)
    beta = .002 * (80 / 40)
    return beta * (overdrive * drop - .5 * drop * drop) * (1 + .03 * vd)


class MOSLevel1Bounds(unittest.TestCase):
    def test_forward_current_in_cutoff_triode_and_saturation(self):
        for vd in (.25, 2.5):
            curves = []
            for vb in (0., -.65):
                with self.subTest(drain=vd, bulk=vb):
                    vg, supply_i = run_owned_spice(f"""Owned static NMOS
VD d 0 {vd}
VG g 0 0
VB b 0 {vb}
M1 d g 0 b N1 W=80u L=40u
.model N1 NMOS (LEVEL=1 VTO=.8 KP=.002 GAMMA=.35 PHI=.7 LAMBDA=.03 IS=1e-30)
.temp 27
.options TNOM=27
.dc VG 0 3.9 0.1
.end
""", "i(VD)")
                    observed = -supply_i
                    expected = owned_static_core(vg, vd, vb)
                    self.assertEqual(len(vg), 40)
                    np.testing.assert_allclose(vg, np.linspace(0., 3.9, 40), rtol=0, atol=1e-10)
                    np.testing.assert_allclose(observed, expected, rtol=2e-6, atol=5e-11)
                    curves.append(observed)
            # A false bulk-to-source short must not pass the same oracle.
            self.assertGreater(float(np.max(curves[0] - curves[1])), 1e-4)
            # A wrong W/L of 1 instead of 2 is also observable.
            self.assertGreater(float(np.max(curves[0])) * .5, 1e-3)

    def test_operating_point_is_not_zero_charge_initialization(self):
        # Gate stays below threshold. A precharged output is a very different
        # transient from an explicitly uncharged capacitor, even in this
        # simple MOS-bearing test circuit. Do not choose silently for the user.
        authored = """Owned MOS load startup, no switching stimulus
VDD rail 0 3
VG gate 0 0
Rload rail out 1k
Cload out 0 10n IC=0
M1 out gate 0 0 N1 W=80u L=40u
.model N1 NMOS (LEVEL=1 VTO=.8 KP=.002 IS=1e-30)
.options method=gear
.tran .025u 60u 0 .025u{initial}
.end
"""
        tu, empty = run_owned_spice(authored.format(initial=" UIC"), "v(out)")
        to, precharged = run_owned_spice(authored.format(initial=""), "v(out)")
        self.assertGreater(tu[-1], 59.99e-6)
        self.assertGreater(to[-1], 59.99e-6)
        self.assertTrue(np.all(np.diff(tu) > 0) and np.all(np.diff(to) > 0))
        for at in (1e-6, 10e-6, 60e-6):
            empty_v = np.interp(at, tu, empty)
            charged_v = np.interp(at, to, precharged)
            self.assertAlmostEqual(empty_v, 3 * -math.expm1(-at / 10e-6), delta=4e-4)
            self.assertAlmostEqual(charged_v, 3, delta=1e-7)
        self.assertGreater(np.interp(1e-6, to, precharged) - np.interp(1e-6, tu, empty), 2.7)
