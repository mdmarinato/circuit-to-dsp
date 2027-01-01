"""Compiled fixed joined visible signal path, no native/physical promotion."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_full_vult import ROOT,CASES,source,LIMIT

class BMC032FullVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-full-vult-867.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ace69ea5bb5cb5164f648d46b2fff747e14c4442c1d7fd940b3f2aed4554dc56")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(6,6,8192))
        for row in r["rows"]:
            self.assertLessEqual(max(row[k]for k in ("js_ideal_error_v","native_ideal_error_v","spice_ideal_error_v","js_spice_error_v","native_spice_error_v")),LIMIT)
        self.assertFalse(r["actual_native_graph_or_plugin_or_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_four_outputs_and_input_gain(self):
        s=source(CASES[0])
        self.assertIn("val dry=",s)
        self.assertIn("return (dry,nb,nl,out)",s)
