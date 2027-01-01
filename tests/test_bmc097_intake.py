"""Preserve original conflict and unverified native routing."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from scripts.check_bmc097_intake import ROOT,HASHES,pinned


class BMC097IntakeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc097-intake-723.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"cf7f4bdd3bdb6253df40ae3e525525b2b0e92e7a582a522d91bb05ab87202aad")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(len(r["visible_stage_roles"]),6)
        self.assertEqual((r["visible_upper_label"],r["visible_lower_label"]),("NEGOUT","POSOUT"))
        self.assertEqual((r["prose_upper_output"],r["prose_lower_output"]),("positive","negative"))
        self.assertTrue(r["schematic_prose_position_conflict"])
        self.assertEqual(r["visible_normal_pairs"],[["NEGOUT","NEGRET"],["POSOUT","POSRET"]])
        self.assertEqual((r["bom_100k_quantity"],r["bom_1k_quantity"],r["bom_1N4148_quantity"]),(15,3,8))
        self.assertFalse(r["native_pin_net_export_qualified"])
        self.assertFalse(r["actual_board_jack_and_polarity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["author_pdf"]["/convert"]["http"],422)
        self.assertEqual(r["author_pdf"]["/schematic-review?page=3"]["status"],"needs_review")
        with TemporaryDirectory()as temp:
            with self.assertRaises(ValueError):pinned(temp)
            (Path(temp)/"index.html").write_bytes(b"changed")
            with self.assertRaises(ValueError):pinned(temp)

    def test_catalog_does_not_promote(self):
        catalog=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        row=next(c for c in catalog["cases"]if c["id"]=="bmc097-rectifier-recombiner")
        self.assertEqual(row["state"],"observed_review")
        self.assertEqual({a["sha256"]for a in row["assets"][:2]},set(HASHES.values()))
        self.assertIn("NEGOUT",row["observed"])
        self.assertIn("prose",row["observed"])
        self.assertIn("16 zero-state refusals",row["observed"])
        self.assertIn("172,800 scalar comparisons",row["observed"])
        self.assertIn("database/source-revision-audits/bmc097-jack-reference-734.json",row["repo_evidence"])
        self.assertIn("32 selected-segment refusals",row["observed"])
        self.assertIn("8 below the lower endpoint still refuse",row["observed"])
        self.assertIn("database/source-revision-audits/bmc097-candidate-rectifier-adjacent-731.json",row["repo_evidence"])
        self.assertIn("database/source-revision-audits/ideal-rectifier-recombiner-runtime-727.json",row["repo_evidence"])
        for path in row["repo_evidence"]:
            if path.endswith(".json"):
                receipt=json.loads((ROOT/path).read_text())
                self.assertFalse(receipt["whole_circuit_DSP_qualified"])
                self.assertEqual(receipt["physical_fidelity"],"not_run")
        card=(ROOT/"web/source-catalog.html").read_text().split('id="case-bmc097-rectifier-recombiner"',1)[1].split("</details>",1)[0]
        self.assertNotIn('class="scoped-reference"',card)
