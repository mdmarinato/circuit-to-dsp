"""Preserve original revision and signal polarity conflicts."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc049_intake import ROOT,HASHES,pinned


class BMC049IntakeTest(TestCase):
    def test_receipt_and_negatives(self):
        raw=(ROOT/"database/source-revision-audits/bmc049-intake-689.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5a77e5093340d0d054d91da1ed95d8559a84d452487245c69e1c3053d94bcf3a")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual((r["schematic_visible_channels"],r["older_description_channels"]),(5,4))
        self.assertEqual((r["revision_expansion_channels"],r["older_expansion_text_channels"]),(10,8))
        self.assertEqual((r["visible_summer"]["visible_post_cell_inversions"],r["prose_post_cell_inversions"]),(1,2))
        self.assertTrue(r["source_polarity_and_revision_conflict"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["physical_knob_polarity_and_MX_expansion_qualified"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=2"]["status"],"needs_review")
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):pinned(temp)

    def test_catalog_no_playable_promotion(self):
        catalog=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in catalog["cases"] if c["id"]=="bmc049-attenuverting-mixer-r2")
        self.assertEqual(r["state"],"observed_review")
        self.assertEqual({a["sha256"] for a in r["assets"][:2]},set(HASHES.values()))
        self.assertEqual(r["assets"][2]["sha256"],"d04ab72ab116a4d3704ebbef96f3ce8e4e00cf753da9d65a418d0b192f392ac6")
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc049-attenuverting-mixer-r2"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
        self.assertIn("two post-cell inversions",card)

    def test_catalog_links_all_bounded_receipts_without_scope_elevation(self):
        catalog=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        row=next(c for c in catalog["cases"] if c["id"]=="bmc049-attenuverting-mixer-r2")
        self.assertEqual(row["state"],"observed_review")
        for path in row["repo_evidence"]:
            if path.endswith(".json"):
                receipt=json.loads((ROOT/path).read_text())
                self.assertFalse(receipt["whole_circuit_DSP_qualified"])
                self.assertEqual(receipt["physical_fidelity"],"not_run")
        self.assertIn("204 high-frequency refusals",row["observed"])
        self.assertIn("16 refusals",row["observed"])
        self.assertIn("Linked author rev 1 erratum",row["observed"])
        self.assertIn("216/224", row["observed"])
        self.assertIn("8 overload refusals", row["observed"])
        self.assertIn("database/source-revision-audits/bmc049-mx-expansion-704.json", row["repo_evidence"])
        self.assertIn("database/source-revision-audits/ideal-mx-mixer-holdout-707.json", row["repo_evidence"])
