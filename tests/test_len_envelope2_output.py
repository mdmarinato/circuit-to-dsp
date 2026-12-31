"""Preserve both original conflicting source interpretations and refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_output import ROOT,VARIANTS,reference

class LenEnvelope2OutputTests(TestCase):
    def test_original_output_observations_and_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-output-459.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"db5aace1d161d2d02a85a8418543c4d9a651a25977fb8ccad61fddec1f483237")
        r=json.loads(raw)
        self.assertEqual(r["observations"],192)
        self.assertEqual(len(r["rows"]),6)
        self.assertTrue(all(not v["pass"] and v["max_complex_error"]>r["limit"] for v in r["rows"]))
        self.assertTrue(r["negative_control"]["refused"])
        self.assertGreater(r["interpretation_max_complex_difference_at_100k_load"],.8)
        self.assertEqual(r["dac_nominal_full_scale_volts"],4.095)
        self.assertFalse(r["installed_parts_verified"])
        self.assertFalse(r["TL072_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_conditionally_different_source_values(self):
        a,b=[reference(*x,100000,2000)[3] for x in VARIANTS.values()]
        self.assertGreater(abs(a-b),.5)
