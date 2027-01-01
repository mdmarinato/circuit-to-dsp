"""Keep exact source discrepancies and refusal status visible."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from scripts.check_bmc103_intake import ROOT, HASHES, pinned


class BMC103IntakeTest(TestCase):
    def test_receipt_and_negatives(self):
        raw = (ROOT / "database/source-revision-audits/bmc103-intake-699.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "ed864403241e9400fd38af293d2819fd4b2754c1034f1b874cc707e659aef92f")
        result = json.loads(raw)
        self.assertEqual(result["source_sha256"], HASHES)
        self.assertEqual(result["visible_input_normal_edges"], [[1, 2], [2, 3], [3, 4]])
        self.assertEqual([c["type"] for c in result["visible_cells"]],
                         ["hard", "hard", "soft", "soft"])
        self.assertEqual(result["visible_cells"][3]["makeup_feedback_ohm"], 330000)
        self.assertEqual(result["bom_330k_quantity"], 0)
        self.assertIsNone(result["installed_soft_LED_makeup_ohm"])
        self.assertIsNone(result["red_LED_orderable"])
        self.assertFalse(result["native_pin_net_export_qualified"])
        self.assertFalse(result["physical_jack_pin_assignment_qualified"])
        self.assertFalse(result["whole_circuit_DSP_qualified"])
        self.assertEqual(result["author_pdf"]["/circuit-graph"]["http"], 422)
        self.assertEqual(result["author_pdf"]["/convert"]["http"], 422)
        self.assertEqual(result["author_pdf"]["/schematic-review?page=2"]["status"], "needs_review")
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                pinned(temp)
            (Path(temp) / "index.html").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                pinned(temp)

    def test_catalog_does_not_promote_review(self):
        data = json.loads((ROOT / "database/schematic-test-cases.json").read_text())
        row = next(c for c in data["cases"] if c["id"] == "bmc103-clipper-bank")
        self.assertEqual(row["state"], "observed_review")
        self.assertEqual({a["sha256"] for a in row["assets"][:2]}, set(HASHES.values()))
        self.assertIn("330 kΩ", row["observed"])
        self.assertIn("32/32", row["observed"])
        self.assertIn("72/72", row["observed"])
        self.assertIn("closed pair 4/5", row["observed"])
        self.assertIn("24 below-domain and 20 above-domain refusals", row["observed"])
        self.assertIn("database/source-revision-audits/bmc103-bounded-inverse-706.json", row["repo_evidence"])
        self.assertEqual(row["assets"][2]["sha256"],
                         "36cf86e977cce728195c58af98d6f2f7cd8f542cb3a3a49172592c467fd98fed")
        for path in row["repo_evidence"]:
            if path.endswith(".json"):
                receipt = json.loads((ROOT / path).read_text())
                self.assertFalse(receipt["whole_circuit_DSP_qualified"])
                self.assertEqual(receipt["physical_fidelity"], "not_run")
        self.assertIn("database/source-revision-audits/bmc103-intake-699.json",
                      row["repo_evidence"])
        card = (ROOT / "web/source-catalog.html").read_text().split(
            'id="case-bmc103-clipper-bank"', 1)[1].split("</details>", 1)[0]
        self.assertNotIn('class="scoped-reference"', card)
