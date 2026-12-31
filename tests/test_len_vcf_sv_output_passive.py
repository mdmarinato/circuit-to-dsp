"""Actual isolated original passive network, not chip response."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_output_passive import ROOT,FRACTIONS,DRIVES,FREQS

class LenVCFSVOutputPassiveTests(TestCase):
    def test_actual_passive_output_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-output-passive-471.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c850ee93f9361c5a49f88f7341564f29c7bf711cd466ba8c152bfe763cb01e13")
        d=json.loads(raw)
        self.assertEqual(len(d["rows"]),len(FRACTIONS)*len(DRIVES))
        self.assertEqual(d["observations"],315)
        self.assertEqual(d["frequencies_hz"],list(FREQS))
        self.assertTrue(all(v["pass"] for v in d["rows"]))
        self.assertTrue(d["negative_control"]["refused"])
        self.assertFalse(d["CEM3320_outputs_qualified"])
        self.assertFalse(d["actual_pot_curve_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
