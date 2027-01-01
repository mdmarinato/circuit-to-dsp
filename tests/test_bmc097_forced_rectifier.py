"""Preserve branch-state conditional results and zero ambiguity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc097_forced_rectifier import ROOT,PRIOR,GRAPH,expected,deck


class BMC097ForcedRectifierTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-forced-rectifier-725.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a15241b00abd692311fbf3a900cc2525a737b32d3dd14e0f29f611255bd91641")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["graph_receipt_sha256"]),(PRIOR,GRAPH))
        self.assertEqual((r["tested"],r["passes"],r["zero_branch_refused"]),(96,96,16))
        for row in r["rows"]:
            wanted=expected(row["desired_output_sign"],row["input_v"],row["source_resistance_ohm"],
                            row["load_ohm"],row["imposed_voltage_from_typical_graph"]["typical_forward_v"])
            if wanted is None:
                self.assertEqual(row["status"],"refused_zero_branch_ambiguity")
                self.assertNotIn("actual",row)
            else:
                self.assertEqual(row["expected"],wanted)
                self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],wanted)),r["voltage_limit_v"])
        self.assertTrue(all(v>.3 for v in r["pre_diode_feedback_mutant_errors_v"].values()))
        self.assertFalse(r["actual_diode_current_voltage_and_switching_qualified"])
        self.assertFalse(r["physical_polarity_and_jacks_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):deck(1,0.,0.,10000.,.4)
