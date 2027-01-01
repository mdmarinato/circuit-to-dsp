"""Keep necessary total-current domain distinct from an actual transistor split."""
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_current_boundary import ROOT,PRIOR,GRAPH,BASES,COLLECTORS,DELTAS,expected


class BMC080CurrentBoundaryTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-current-boundary-770.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bd5e52a776a62986d355d00324cfc681b2f1336e64cab4d141efcf2ee710407f")
        r=json.loads(raw)
        self.assertEqual((r["visible_review_sha256"],r["graph_receipt_sha256"]),(PRIOR,GRAPH))
        self.assertEqual(len(r["rows"]),len(BASES)*len(COLLECTORS)*len(DELTAS))
        self.assertEqual((r["passes"],r["inside_necessary_sum"],r["outside_necessary_sum"]),(72,36,36))
        for row in r["rows"]:
            want=expected(row["imposed_sink_base_v"],row["imposed_emitter_minus_collector_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual_source_current_a"],want)),r["limit_a"])
        self.assertGreater(r["wrong_emitter_series_error_a"],89e-6)
        self.assertTrue(r["actual_tail_equals_sum_not_established"])
        self.assertFalse(r["actual_transistor_base_currents_and_split_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
