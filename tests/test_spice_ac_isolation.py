"""An authored implicit option must not contaminate later independent references."""
import math
import subprocess
from unittest.mock import patch
import unittest

from scripts.spice_decks import ac_responses

BASE=".netlist\nR1 in out 1k\nC1 out 0 10n\n.end"
POISON=BASE.replace(".end",".options cshunt=1u\n.end")


class AcVariantIsolationTests(unittest.TestCase):
    def test_broken_worker_fails_closed(self):
        with patch("scripts.spice_decks.subprocess.run",side_effect=subprocess.CalledProcessError(2,["worker"])):
            with self.assertRaisesRegex(ValueError,"Isolated ngspice"):
                ac_responses({"bad":BASE},[1000.])
        for output in ("[]","[[[0]]]",'[[[NaN, 0]]]'):
            with self.subTest(output=output),patch("scripts.spice_decks.subprocess.run",return_value=subprocess.CompletedProcess([],0,stdout=output)):
                with self.assertRaisesRegex(ValueError,"Incomplete isolated"):
                    ac_responses({"bad":BASE},[1000.])

    def test_implicit_capacitance_cannot_leak_to_next_variant(self):
        rows=ac_responses({"plain":BASE,"implicit":POISON,"next_plain":BASE},[1000.])
        expected=1/math.sqrt(1+(2*math.pi*1000*1000*10e-9)**2)
        self.assertAlmostEqual(abs(rows["plain"][0]),expected,places=10)
        self.assertLess(abs(rows["implicit"][0]),expected/5)
        self.assertAlmostEqual(abs(rows["next_plain"][0]),expected,places=10)
        self.assertAlmostEqual(abs(ac_responses({"next_call":BASE},[1000.])["next_call"][0]),expected,places=10)
