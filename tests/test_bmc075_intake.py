"""Keep actual source discrepancies visible and avoid unsupported promotion."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc075_intake import ROOT,HASHES,pinned


class BMC075IntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-intake-735.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"59e2e49763586b3e34cfdcef801b55bfcaa03c0298aef8cf992474368a3a2689")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["visible_feedback_cap_f"],r["bom_feedback_cap_f"],r["prose_feedback_cap_f"]),(100e-12,100e-12,470e-12))
        self.assertTrue(r["feedback_cap_document_conflict"])
        self.assertIsNone(r["actual_fitted_feedback_cap_f"])
        self.assertEqual(r["visible_CD4066_supply"],{"VDD14":"+12V","VSS7":"0V"})
        self.assertTrue(r["wiring_prose_ground_jack_conflict"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["body"],"Crop the scan to fewer labels.")
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_switch_timing_and_gate_qualified"])
        with TemporaryDirectory()as temp:
            with self.assertRaises(ValueError):pinned(temp)

    def test_catalog_boundary(self):
        data=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        row=next(c for c in data["cases"]if c["id"]=="bmc075-envelope-follower")
        self.assertEqual(row["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in row["assets"][:2]},set(HASHES.values()))
        self.assertIn("100 pF",row["observed"])
        self.assertIn("470 pF",row["observed"])
        self.assertIn("ground jack",row["observed"])
        self.assertIn("194 refused",row["observed"])
        self.assertIn("18 equality refusals",row["observed"])
        self.assertIn("database/source-revision-audits/bmc075-tl074-input-744.json.gz",row["repo_evidence"])
        for path in row["repo_evidence"]:
            if path.endswith(".json"):
                receipt=json.loads((ROOT/path).read_text())
                self.assertFalse(receipt["whole_circuit_DSP_qualified"])
                self.assertEqual(receipt["physical_fidelity"],"not_run")
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc075-envelope-follower"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
