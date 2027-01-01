"""Keep both original assembly variants and their unverified native mapping distinct."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from scripts.check_bmc094_intake import ROOT, HASHES, pinned


class BMC094IntakeTest(TestCase):
    def test_receipt_and_negatives(self):
        raw = (ROOT / "database/source-revision-audits/bmc094-intake-709.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "274b04a208af613c4160011bdcf5f273aa9b77c26db8c410c36a8467846b6088")
        r = json.loads(raw)
        self.assertEqual(r["source_sha256"], HASHES)
        self.assertEqual((r["schematic_visible_channels"], r["author_repeated_channels"]), (1, 8))
        self.assertEqual((r["bom_TL084_packages"], r["bom_TL084_DIP_pins"]), (4, 14))
        self.assertTrue(r["visible_wiper_shorted_to_ground_end"])
        self.assertEqual((r["nominal_trimmer_ohm"], r["optional_mic_trimmer_ohm"]), (50000, 10000))
        self.assertEqual(r["per_leg_parallel_capacitors_f"], [10e-6, 10e-9])
        self.assertTrue(r["calibration_text_BMC84_vs_cover_BMC094"])
        self.assertFalse(r["native_DB25_numbered_mapping_obtained"])
        self.assertFalse(r["board_ground_fill_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"], 422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=2"]["status"], "needs_review")
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                pinned(temp)
            (Path(temp)/"index.html").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                pinned(temp)

    def test_catalog_boundary(self):
        data = json.loads((ROOT / "database/schematic-test-cases.json").read_text())
        row = next(c for c in data["cases"] if c["id"] == "bmc094-trimmed-balanced-outs")
        self.assertEqual(row["state"], "observed_review")
        self.assertEqual({a["sha256"] for a in row["assets"][:2]}, set(HASHES.values()))
        self.assertIn("BMC84", row["observed"])
        self.assertIn("DB25", row["observed"])
        self.assertIn("192 refusals",row["observed"])
        self.assertIn("original engine refused POLY",row["observed"])
        self.assertIn("24 unique signal contacts",row["observed"])
        self.assertIn("262,144",row["observed"])
        self.assertIn("database/source-revision-audits/ideal-trimmed-balanced-holdout-720.json",row["repo_evidence"])
        self.assertIn("neither candidate document certifies native BMC094",row["observed"])
        self.assertIn("database/source-revision-audits/bmc094-db25-reference-716.json",row["repo_evidence"])
        self.assertIn("database/source-revision-audits/bmc094-input-jack-reference-717.json",row["repo_evidence"])
        self.assertIn("database/source-revision-audits/bmc094-tl084-boundary-713.json.gz",row["repo_evidence"])
        for path in row["repo_evidence"]:
            if path.endswith(".json"):
                receipt=json.loads((ROOT/path).read_text())
                self.assertFalse(receipt["whole_circuit_DSP_qualified"])
                self.assertEqual(receipt["physical_fidelity"],"not_run")
        card = (ROOT / "web/source-catalog.html").read_text().split(
               'id="case-bmc094-trimmed-balanced-outs"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
