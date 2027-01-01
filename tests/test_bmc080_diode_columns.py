"""Complete forced-current population, never extrapolate beyond the exact graph."""
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_diode_columns import ROOT,PRIOR,GRAPH,DIODE_SHA,CURRENTS,segment


class BMC080DiodeColumnTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-diode-columns-767.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7997fcc115c4fb6c41fb9af91872201c304a012a99188154b426d9687c7aaed4")
        r=json.loads(raw)
        self.assertEqual((r["visible_review_sha256"],r["graph_receipt_sha256"],r["manufacturer_pdf_sha256"]),(PRIOR,GRAPH,DIODE_SHA))
        self.assertEqual(len(r["rows"]),len(CURRENTS)**2)
        self.assertEqual((r["tested"],r["passes"],r["domain_refused"]),(36,36,64))
        graph=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_text())["diode_family_typical_low_current_graph"]
        for row in r["rows"]:
            seg=[segment(c,graph)for c in row["forced_column_currents_a"]]
            self.assertEqual(row["domains"],[s["status"]for s in seg])
            if all(s["status"]=="conditional_graph_segment"for s in seg):
                expected=seg[0]["expected_nodes_v"]+seg[1]["expected_nodes_v"]
                self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"][:14],expected)),r["voltage_limit_v"])
            else:
                self.assertEqual(row["status"],"refused_at_least_one_column")
                self.assertNotIn("actual",row)
        self.assertGreater(r["bypassed_diode_mutant_error_v"],.45)
        self.assertFalse(r["actual_fitted_diode_and_current_control_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
