"""Six-output conditional compiled route, no hardware qualification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_six_vult import ROOT,source,profiles,JS,CPP

class BMC066SixVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-six-vult-882.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ba800868df0201572f67d296e48bd500fcad6ead7158be692d595aec39bbd221")
        r=json.loads(raw)
        self.assertEqual((r["js_passes"],r["native_passes"],r["scalar_comparisons_per_host"]),(12,12,294912))
        self.assertFalse(r["actual_TL072_jacks_or_plugin_ABI_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertTrue(all(q["native_pass"]and q["js_pass"]for q in r["rows"]))
    def test_six_output_abi_in_scoped_host(self):
        self.assertIn("return (o0,o1,o2,o3,o4,o5)",source(profiles()[0]))
        self.assertIn("length:6",JS)
        self.assertIn("Circuit_route_ret_5(c)",CPP)
