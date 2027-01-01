"""Forced unequal gang positions are not physical tolerance claims."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_dual_gang import ROOT,parameters,LIMIT

class BMC032DualGangTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-dual-gang-863.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a1932be4b580673a50d4c5b317cb3fb74651d1bf5e2a2919ddd0e9369923df50")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(144,144))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["forced_equal_gang_mutation_error"],.03)
        self.assertTrue(r["forced_pairs_not_manufacturer_tracking_tolerance"])
        self.assertFalse(r["actual_gang_tracking_or_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_unequal_gang_equations(self):
        a,b,kb,kl,w,q=parameters((.25,.9),.5)
        self.assertNotEqual(kb,kl)
        self.assertAlmostEqual(w*w,kb*kl)
