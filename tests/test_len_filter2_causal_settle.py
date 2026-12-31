import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_causal_settle import BASE_SHA
ROOT=Path(__file__).resolve().parents[1]
class Filter2CausalSettleTests(TestCase):
    def test_extended_same_candidate_original_refusals_preserved(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-causal-settle-367.json").read_text())
        self.assertEqual(r["original_receipt_sha256"],BASE_SHA);self.assertTrue(r["original_refusals_retained"])
        self.assertEqual(r["unchanged_idle_limit_v"],1e-8)
        for x,settle,native_idle in zip(r["extended"],(24000,48000),(7,8)):
            self.assertEqual(x["settle_samples"],settle)
            for name,expected in (("JS",8),("native",native_idle)):
                a=[v[name] for v in x["observations"] if v["active"]];i=[v[name] for v in x["observations"] if not v["active"]]
                self.assertEqual(sum(v["pass"] for v in a),8);self.assertEqual(sum(v["pass"] for v in i),expected)
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
