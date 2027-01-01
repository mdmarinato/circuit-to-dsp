"""Refuse power-up and forbidden simultaneous release rather than choose priority."""
import json
from unittest import TestCase
from scripts.check_bmc071_latch_states import ROOT,advance,oracle,measure,OFF,ON,UNKNOWN,FORBIDDEN
class BMC071LatchStatesTests(TestCase):
    def test_exhaustive_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-latch-states-1132.json").read_text())
        self.assertEqual(r,measure())
        self.assertEqual((r["joint_sequences"],r["joint_decisions"],r["joint_matches"]),(65536,524288,524288))
        self.assertFalse(r["actual_powerup_state_release_order_metastability_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_ambiguity(self):
        self.assertEqual(advance(UNKNOWN,0,0),UNKNOWN)
        self.assertEqual(advance(ON,1,1),FORBIDDEN)
        self.assertEqual(advance(FORBIDDEN,0,0),UNKNOWN)
        self.assertEqual(advance(FORBIDDEN,1,0),ON)
        self.assertEqual(advance(FORBIDDEN,0,1),OFF)
        self.assertEqual(oracle(FORBIDDEN,0,0),UNKNOWN)
        self.assertEqual(advance(ON,1,0),ON)
        with self.assertRaises(ValueError):advance(UNKNOWN,2,0)
