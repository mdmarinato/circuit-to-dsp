import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_filter2_intake import HASHES,GIT_HASHES,pinned,REVISION
ROOT=Path(__file__).resolve().parents[1]
class Filter2IntakeTests(TestCase):
    def test_actual_literal_inventory_and_preserved_strict_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-intake-353.json").read_text())
        self.assertEqual(r["source_revision"],REVISION);self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2);self.assertEqual(r["cad_export_diagnostic"],"")
        c=r["literal_unique_contact_inventory"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(76,56,238,238))
        self.assertEqual(c["declared_missing_from_xml"],[]);self.assertEqual(c["observed_without_unit_declaration"],[])
        self.assertEqual(r["strict_schematic"],{"status":"refused","reason":"Missing or duplicate declared unit pins."})
        self.assertEqual(r["strict_board"],r["strict_schematic"])
        self.assertEqual(len(r["pinless_components"]),6)
        self.assertEqual(sum(v["type"]=="thru_hole" for v in r["anonymous_board_pads"]),12)
        self.assertEqual(sum(v["type"]=="np_thru_hole" for v in r["anonymous_board_pads"]),2)
        self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
    def test_missing_and_changed_source_refused(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):pinned(tmp)
            (Path(tmp)/next(iter(HASHES))).write_text("changed")
            with self.assertRaisesRegex(ValueError,"byte identity differs"):pinned(tmp)
