"""Forced forward graph domain refuses invalid source column currents."""
import json
from unittest import TestCase
from scripts.check_bmc115_diode_columns import ROOT,GRAPH
class BMC115DiodeColumnsTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-diode-columns-1074.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["domain_refusals"]),(81,36,45))
        self.assertEqual(r["candidate_graph_sha256"],GRAPH)
        for q in r["rows"]:
            if q["status"]=="refused_domain":
                self.assertFalse(q["numeric_pass"])
                self.assertNotIn("actual_v",q)
            else:
                self.assertLessEqual(q["voltage_error_v"],r["voltage_limit_v"])
                self.assertLessEqual(q["current_error_a"],r["current_limit_a"])
        self.assertFalse(r["installed_1N4148_and_actual_BJT_bias_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
