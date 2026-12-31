"""Wet stage common-mode rejection is not waived by nonzero target passes."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_wet_ac import ROOT,reference,deck

class LenFXWetACTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-wet-ac-556.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"be370a9b3de39d2c5b5ffbda6315ae46d702b5955c98daf8fb1bc8582a405d92")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(144,119))
        nz=[x for x in r["rows"]if not x["zero_target"]];z=[x for x in r["rows"]if x["zero_target"]]
        self.assertEqual((len(nz),sum(x["pass"]for x in nz)),(108,108))
        self.assertEqual((len(z),sum(x["pass"]for x in z)),(36,11))
        self.assertGreater(max(x["absolute_error_V"]for x in z),5e-5)
        self.assertGreater(r["invented_direct_feedback_model_difference_V"],.35)
        self.assertTrue(r["ideal_forced_zero_ohm_port_refused_before_AC_due_to_DC_feedback_boundary"])
        self.assertFalse(r["actual_ABE_output_impedance_verified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_nodal_condition_and_negative(self):
        with self.assertRaises(ValueError):reference(0,.01,-.01,1000)
        self.assertAlmostEqual(abs(reference(100,.01,.01,1000)),0,places=10)
        self.assertGreater(abs(reference(100,.01,-.01,1000,True)-reference(100,.01,-.01,1000)),.35)
        self.assertIn("Van amex 0 DC 0 AC 0.01 180",deck("MODEL",100,.01,-.01))
