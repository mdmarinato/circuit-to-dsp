"""Fixed Vult compiled core receipt without hardware promotion."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_core_vult import ROOT,source,LIMIT

class BMC032CoreVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-core-vult-866.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"303a9b664f709077f8b121f9ef23645d2f88c0ad229db6c6237947d34698d747")
        r=json.loads(raw)
        self.assertEqual((r["js_passes"],r["native_passes"],len(r["rows"]),r["frames_per_case"]),(18,18,18,8192))
        self.assertLessEqual(max(q["js_error_v"]for q in r["rows"]),LIMIT)
        self.assertLessEqual(max(q["native_error_v"]for q in r["rows"]),LIMIT)
        self.assertTrue(r["compiled_fixed_core_not_full_signal_or_physical"])
        self.assertFalse(r["actual_plugin_realtime_or_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_generator_persistent_states_and_four_outputs(self):
        s=source((.25,.9),.5)
        for text in ("mem bp","mem lp","mem prior","return (plus,diff,nb,nl)"):
            self.assertIn(text,s)
