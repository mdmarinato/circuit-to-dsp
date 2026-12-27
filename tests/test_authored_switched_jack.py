"""Numeric two-state ideal jack bench; no production model or importer."""
import unittest

import numpy as np

from scripts.spice_decks import ac_responses

FREQUENCIES = (20, 1000, 20000)
STATES = {"normal": (1, 0), "inserted": (0, 1)}

# OUT is common/tip. NORM goes to 100k; PLUG goes to 10k.
# Snapshot each positively declared contact state into a literal resistance.
# This is not a transient switch-device or plug-in transition oracle.
CIRCUIT = """.netlist
Eamp raw 0 in {feedback} 100000
Rp raw pole 1000
Cp pole 0 0.000015915494309189535
Ebuffer buffer 0 pole 0 1
Rseries buffer out 1000
Rcontactnormal out norm {normal}
Rcontactplug out plug {plug}
Rnormal norm 0 100000
Rplug plug 0 {load}
.end
"""


def circuit(bits, *, feedback="buffer", control="cn 0", load=10000):
    # Reversing the normal control pins reverses the control differential.
    normal = bits[0] if control == "cn 0" else -bits[0]
    return CIRCUIT.format(normal="1m" if normal > 0.5 else "1e12",
                          plug="1m" if bits[1] > 0.5 else "1e12",
                          feedback=feedback, load=load)


def analytical(name, feedback, frequency):
    on, off = 0.001, 1e12
    resistance_a, resistance_b = ((100000 + on, 10000 + off) if name == "normal"
                                  else (100000 + off, 10000 + on))
    load = 1 / (1 / resistance_a + 1 / resistance_b)
    divider = load / (1000 + load)
    gain = 100000 / (1 + 1j * frequency / 10)
    beta = 1 if feedback == "buffer" else divider
    buffer = gain / (1 + gain * beta)
    out = buffer * divider
    return (buffer, out, out * 100000 / resistance_a, out * 10000 / resistance_b)


class AuthoredSwitchedJackTests(unittest.TestCase):
    def test_states_and_feedback_positions_against_independent_kcl(self):
        variants = {(name, feedback): circuit(bits, feedback=feedback)
                    for name, bits in STATES.items() for feedback in ("buffer", "out")}
        actual = ac_responses(variants, FREQUENCIES, probes=("buffer", "out", "norm", "plug"))
        for name, feedback in variants:
            with self.subTest(state=name, feedback=feedback):
                expected = [analytical(name, feedback, f) for f in FREQUENCIES]
                np.testing.assert_allclose(actual[(name, feedback)], expected, rtol=2e-7, atol=2e-11)
        self.assertGreater(abs(actual["normal", "buffer"][0][1] -
                               actual["inserted", "buffer"][0][1]), 0.08)
        self.assertGreater(abs(actual["inserted", "out"][0][1] -
                               actual["inserted", "buffer"][0][1]), 0.08)

    def test_bad_control_floating_contact_and_wrong_load_are_detectable(self):
        variants = {
            "reversed_control": circuit(STATES["normal"], control="0 cn"),
            # Both contacts open, not a mathematically isolated node: the
            # declared finite ROFF leaves leakage. No third state is authorized.
            "both_open": circuit((0, 0)),
            "wrong_plugin_load": circuit(STATES["inserted"], load=100000),
        }
        actual = ac_responses(variants, [20], probes=("buffer", "out", "norm", "plug"))
        target = analytical("normal", "buffer", 20)
        for mutant in ("reversed_control", "both_open"):
            buffer, tip, normal, plug = actual[mutant][0]
            self.assertGreater(abs(tip - target[1]), 0.009)
            self.assertLess(max(abs(normal), abs(plug)), 2e-7)
            self.assertLess(abs(buffer - tip), 1e-8)
        target = analytical("inserted", "buffer", 20)
        self.assertGreater(abs(actual["wrong_plugin_load"][0][1] - target[1]), 0.08)
