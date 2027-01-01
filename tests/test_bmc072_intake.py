"""Keep the original six populations and analog discrepancies distinct."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc072_intake import ROOT,HASHES,pinned
class BMC072IntakeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-intake-1141.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(len(r["source_function_populations"]),6)
        self.assertTrue(r["source_threshold_conflict"])
        self.assertAlmostEqual(r["ideal_forced_5v_divider_v"],5/101)
        self.assertTrue(r["drawn_four_comparators_used"])
        self.assertTrue(r["drawn_unused_logic_gate_inputs_grounded"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):pinned(td)
    def test_catalog(self):
        d=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        r=next(c for c in d["cases"]if c["id"]=="bmc072-four-input-logic")
        self.assertEqual(r["state"],"observed_blocked")
        self.assertEqual({a["sha256"]for a in r["assets"]},set(HASHES.values()))
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc072-four-input-logic"',1)[1].split("</details>",1)[0]
        for marker in ("0.04950495 V","0.12 V","HTTP 422","unused logic gate"):
            self.assertIn(marker,card)
        self.assertNotIn('class="scoped-reference"',card)
        self.assertEqual(len(r["repo_evidence"]),13)
        for marker in ("96 original truth-table","486/486","62 external threshold","252/252","288/288","19.45 mA"):
            self.assertIn(marker,card)
        for path in r["repo_evidence"]:self.assertTrue((ROOT/path).is_file(),path)
