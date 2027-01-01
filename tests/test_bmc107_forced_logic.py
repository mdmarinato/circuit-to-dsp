"""Verify all four relative comparator decisions under stated branch assumptions."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_forced_logic import ROOT,reference,decisions
class BMC107ForcedLogicTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-forced-logic-992.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1f153d83996d9b495ff9ce8a9990d34c83e457b5ee527c9b3f1fa037bb19a248")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(72,72))
        for q in r["rows"]:
            w=reference(q["rail_v"],*q["forced_raw_v"],q["imposed_drop_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
            self.assertEqual(decisions(q["actual_v"]),q["expected_decisions"])
            self.assertEqual(sum(q["actual_decisions"]),1)
        self.assertFalse(r["actual_threshold_device_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
