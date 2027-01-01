"""Forward-only graph admits no invented states outside the documented domain."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc086_diode_columns import ROOT,PRIOR,GRAPH,DIODE_SHA,oracle


class BMC086DiodeColumnTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"91eeb65304607860111c6c9026d4fede858aa6ed552720eb4f555df32bc27abf")
        r=json.loads(raw)
        self.assertEqual((r["prior_cutoff_sha256"],r["graph_receipt_sha256"],r["manufacturer_pdf_sha256"]),(PRIOR,GRAPH,DIODE_SHA))
        self.assertEqual(len(r["rows"]),72)
        self.assertEqual((r["passes"],r["tested"],r["refused_nonforward"],r["refused_below_graph"],r["refused_above_graph"]),(22,22,15,11,24))
        graph=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_text())["diode_family_typical_low_current_graph"]
        for row in r["rows"]:
            a=oracle(row["forced_lower_v"],row["forced_upper_v"],graph)
            self.assertEqual(a["status"],row["status"])
            if a["status"]=="supported":
                self.assertEqual(len(row["actual"]),32)
                self.assertTrue(row["within_segment"])
                self.assertTrue(row["pass_all"])
            else:
                self.assertNotIn("actual",row)
        self.assertGreater(r["missing_diode_mutant_error_v"],.18)
        self.assertFalse(r["actual_cutoff_amplifier_loading_and_fitted_diode_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
