import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]


class ScopedJSRuntimeEvidenceTests(TestCase):
    def test_actual_independent_synthetic_signal_references(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-scoped-js-runtime-310.json").read_text())
        self.assertEqual(len(r["hosts"]),6)
        self.assertTrue(all(v["reset_exact"] and v["partition_exact"] for v in r["hosts"]))
        a=[v for v in r["observations"] if v["active"]];i=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(72,72))
        self.assertTrue(all(v["pass"] for v in r["observations"]))
        self.assertLess(max(v["db"] for v in a),.001)
        self.assertLess(max(v["deg"] for v in a),.05)
        self.assertLess(max(v["idle_v"] for v in i),1e-8)
        self.assertIn("not browser",r["executed_in"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
