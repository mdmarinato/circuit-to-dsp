"""Held-input averaged conductance and midcycle negative control remain distinct."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_clocked_conductance import ROOT
class BMC034ConductanceTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-clocked-conductance-966.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2d53955d794cc6f1c3b01fc4c20a454790380d690f49607b3ea7982f55de2e02")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["cycles"]),(6,6,32))
        self.assertTrue(all(q["boundary_count"]==32 for q in r["rows"]))
        self.assertAlmostEqual(r["rows"][0]["integrated_conductance_equivalent_ohm"],1/(1/470000+.25/1100))
        self.assertTrue(r["midcycle_assumption_refused"])
        self.assertGreater(r["midcycle_input_step_held_assumption_error_v"],.002)
        self.assertFalse(r["actual_clock_frequency_and_DG202_transition_leakage_qualified"])
        self.assertFalse(r["actual_second_filter_connectivity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
