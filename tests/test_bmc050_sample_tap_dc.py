"""Both source alternatives must remain separate and produce distinct tap values."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_sample_tap_dc import ROOT,TAPS,FRACTIONS,DIRECT_LOADS,TAP_LOADS
class BMC050SampleTapTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-sample-tap-dc-941.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"21fe3579eca0a2564cc04358ccc10ee463c10f28e371007f46fbab650381b074")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(90,90))
        self.assertEqual(len({(q["source_tap"],q["voltage_electrical_fraction"],q["direct_load_ohm"],q["imposed_sample_tap_load_ohm"])for q in r["rows"]}),len(TAPS)*len(FRACTIONS)*len(DIRECT_LOADS)*len(TAP_LOADS))
        self.assertGreater(r["max_knob_10k_load_sample_tap_difference_v"],.45)
        self.assertIsNone(r["actual_sample_tap"])
        self.assertFalse(r["actual_TL072_output_and_CD4066_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
