"""Eight distinct source inputs and two outputs, alternate scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_eight_input_vult import ROOT

class BMC054EightInputVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-eight-input-vult-924.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5af8c0f280c51a7cdcf382cae444b9ff0ccbed1ba56df743ae80bfe8554fea34")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["js_passes"],r["native_passes"],r["scalar_comparisons_per_host"]),(3,3,3,24576))
        self.assertTrue(all(len(q["spice_basis"])==8 and all(len(x)==2 for x in q["spice_basis"]) for q in r["rows"]))
        self.assertFalse(r["actual_8_input_PCB_or_plugin_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
