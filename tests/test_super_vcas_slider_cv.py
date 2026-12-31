"""Conditional passive and nominal gain bounds are not a solved control loop."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_slider_cv import ROOT, reference

class SuperVCAsSliderCVTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-slider-cv-634.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"755b861e41431e35b55e22589a6773fc4fd2d3bb57010bd475b8e8abb217948f")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["numeric_passes"],r["required_gain_in_candidate_range"],
                          r["required_gain_in_candidate_nonnegative_control_range"]),(45,45,42,24))
        self.assertTrue(all(c["required_nominal_control_V"] is None for c in r["rows"] if c["required_positive_current_multiplier"]<=0))
        self.assertGreater(r["wrong_R16_error"],r["limit"])
        self.assertFalse(r["actual_diode_clamp_and_V2164_current_law_qualified"])
        self.assertFalse(r["actual_slider_end_resistance_and_orientation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_loaded_slider_midpoint(self):
        self.assertAlmostEqual(reference(10000,.5,2.5)[0],2.4390243902439024)
        self.assertAlmostEqual(reference(10000,0.,0.)[1],-0.5e-6)
        self.assertAlmostEqual(reference(10000,1.,5.)[1],99.5e-6)
