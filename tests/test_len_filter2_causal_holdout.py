import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_causal_holdout import BASE_SHA, SETTLE, TONES, AMPS
from scripts.check_len_filter2_direct_causal import IDLE, LIMITS
ROOT=Path(__file__).resolve().parents[1]
class Filter2CausalHoldoutTests(TestCase):
    def test_disjoint_fixed_candidate_and_limits(self):
        base=ROOT/"database/source-revision-audits"
        original=json.loads((base/"len-filter2-direct-causal-366.json").read_text())
        receipt=json.loads((base/"len-filter2-causal-holdout-368.json").read_text())
        self.assertEqual(receipt["original_receipt_sha256"],BASE_SHA)
        self.assertTrue(receipt["original_refusals_retained"])
        r=receipt["result"]
        self.assertEqual(r["settle_samples"],SETTLE)
        self.assertEqual(r["tones_hz"],[list(v) for v in TONES])
        self.assertEqual(r["amplitudes_v"],list(AMPS))
        self.assertFalse({f for fs in TONES for f in fs}&{f for fs in original["tones_hz"] for f in fs})
        self.assertEqual([v["identity"] for v in r["hosts"]],[v["identity"] for v in original["hosts"]])
        self.assertTrue(all(v["reset_and_partition_exact"] for v in r["hosts"]))
        self.assertEqual(r["latency_samples"],64)
        self.assertEqual(len(r["observations"]),16)
        for host in ("JS","native"):
            active=[v[host] for v in r["observations"] if v["active"]]
            idle=[v[host] for v in r["observations"] if not v["active"]]
            self.assertEqual(len(active),8);self.assertEqual(len(idle),8)
            self.assertTrue(all(v["pass"] and v["db"]<=LIMITS[0] and v["deg"]<=LIMITS[1] for v in active))
            self.assertTrue(all(v["pass"] and v["idle_v"]<=IDLE for v in idle))
        self.assertFalse(receipt["whole_circuit_DSP_qualified"])
        self.assertEqual(receipt["physical_fidelity"],"not_run")
