import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]


class AudioutInputLeakageTests(TestCase):
    def test_actual_binary32_input_does_not_explain_native_idle_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-input-leakage-294.json").read_text())
        self.assertEqual(len(r["rows"]),48)
        a=[v for v in r["rows"] if v["active"]];i=[v for v in r["rows"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(24,24))
        self.assertLess(r["max_unintended_input_tone_v"],2.32e-11)
        for mode,n in (("native_float",20),("wide_float_literals",24),("wide_decimal_literals",24)):
            for method in ("raw","corrected_diagnostic"):
                key=mode+"_"+method
                self.assertTrue(all(v[key]["pass"] for v in a))
                self.assertEqual(sum(v[key]["pass"] for v in i),n)
        self.assertGreater(max(v["native_float_corrected_diagnostic"]["idle_v"] for v in i),5e-8)
        self.assertLess(max(v["wide_decimal_literals_corrected_diagnostic"]["idle_v"] for v in i),7e-12)
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
