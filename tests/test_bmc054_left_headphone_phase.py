"""Separate loaded follower deviation from passive transfer."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_left_headphone_phase import ROOT,PRIOR,PRIOR_SHA

class BMC054LeftHeadphonePhaseTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-left-headphone-phase-917.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6301684b1a4d9f84f8d2184fc1ba0e2a9c335b49fade178cbfe9f262bdd3a5f0")
        r=json.loads(raw)
        self.assertEqual(sha256(PRIOR.read_bytes()).hexdigest(),PRIOR_SHA)
        self.assertEqual((len(r["rows"]),r["passes"],r["original_refusals_retained"]),(160,116,8))
        self.assertLess(r["maximum_passive_transfer_error"],1e-12)
        self.assertTrue(all(q["pass"]for q in r["rows"]if q["imposed_load_ohm"] in (24.,32.)))
        self.assertFalse(r["physical_impedance_current_drive_or_right_headphone_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
