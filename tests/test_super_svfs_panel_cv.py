"""Source panel current routes retain two opposite summing ports."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_panel_cv import ROOT,reference,deck

class SuperSVFsPanelCVTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-panel-cv-624.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d3cc5151ef693880e58ee460f40a724903e136c4aea1c678918b49c88746a03f")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(63,63))
        self.assertGreater(r["wrong_direct_CV_resistor_error_A"],3e-5)
        self.assertFalse(r["actual_LM4040_reference_pot_angle_and_summing_node_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_current_direction(self):
        self.assertAlmostEqual(reference(0,5,0,0)[2],5/51000)
        self.assertAlmostEqual(reference(0,5,1,0)[3],5/51000)
        self.assertIn("Rdirect2 directmid plusport 150k",deck(5,0,.5,0))
        self.assertIn("Roffset freqw plusport 75k",deck(0,0,.5,1))
