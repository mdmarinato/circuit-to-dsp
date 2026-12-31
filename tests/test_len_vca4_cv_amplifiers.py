"""Translated control amplifier observations; preserve conditional gain range."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_cv_amplifiers import ROOT,TL074_SHA

class LenVCA4CVAmplifierTests(TestCase):
    def test_actual_control_voltage_boundary(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-cv-amplifiers-489.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"cdf24558afe307b5d36778640eb501014dba5a47cecda743ebcb734da0b7f4b0")
        d=json.loads(raw)
        self.assertEqual(d["model_sha256"],TL074_SHA)
        self.assertEqual(len(d["rows"]),64)
        self.assertEqual(d["control_observations"],256)
        self.assertTrue(all(v["pass_cv_only"] for v in d["rows"]))
        self.assertEqual(sum(sum(v["outside_manufacturer_nominal_range"]) for v in d["rows"]),48)
        self.assertFalse(d["actual_LM4040_qualified"])
        self.assertFalse(d["chip_control_input_loading_included"])
        self.assertFalse(d["actual_SSI2164_gain_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
