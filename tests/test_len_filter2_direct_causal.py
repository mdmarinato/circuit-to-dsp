import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_direct_causal import RECEIPT_SHA,selected
ROOT=Path(__file__).resolve().parents[1]
class Filter2DirectCausalTests(TestCase):
    def test_actual_causal_active_pass_and_idle_refusals_preserved(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-direct-causal-366.json").read_text())
        self.assertEqual(r["direct_fit_receipt_sha256"],RECEIPT_SHA);self.assertEqual(len(selected()),4)
        self.assertEqual(len(r["hosts"]),2);self.assertEqual(r["latency_samples"],64)
        self.assertTrue(all(v["reset_and_partition_exact"] for v in r["hosts"]))
        self.assertEqual(len(r["observations"]),16)
        for impl in ("JS","native"):
            a=[v[impl] for v in r["observations"] if v["active"]];i=[v[impl] for v in r["observations"] if not v["active"]]
            self.assertEqual((len(a),len(i)),(8,8));self.assertEqual(sum(v["pass"] for v in a),8);self.assertEqual(sum(v["pass"] for v in i),4)
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
