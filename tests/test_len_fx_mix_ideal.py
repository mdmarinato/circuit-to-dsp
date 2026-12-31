"""Ideal forced dual mix wiper and original output load, not physical controls."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_mix_ideal import ROOT,reference,wiper,deck

class LenFXMixIdealTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-mix-ideal-558.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8f735067a8728c4502f9583ecffe871ba609b7b3a0896043acd01ec275684a8a")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(1620,1620))
        self.assertLess(max(x["absolute_error"]for x in r["rows"]),3.1e-8)
        self.assertGreater(r["wrong_second_R16_times_two_max_difference"],.34)
        self.assertTrue(r["conditional_matched_gang_fraction_not_physical_angle_or_tracking"])
        self.assertFalse(r["physical_pot_tracking_qualified"]);self.assertFalse(r["actual_ABE_wet_and_dry_source_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_loaded_wiper_endpoint_and_isolation(self):
        self.assertEqual(wiper(0,1,0),1);self.assertEqual(wiper(1,1,0),0)
        self.assertAlmostEqual(wiper(.5,1,0),2/9)
        w1,w2,o1,o2=reference(.5,100000,(0,1,0),1000)
        self.assertGreater(abs(o1),.1);self.assertEqual(w2,0);self.assertEqual(o2,0)
        self.assertIn("Vdone dry mixone 0",deck(0,100000,(1,0,0)))
