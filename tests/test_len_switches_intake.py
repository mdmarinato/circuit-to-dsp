import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_switches_intake import HASHES,GIT_HASHES,pinned,REVISION
ROOT=Path(__file__).resolve().parents[1]
class SwitchesIntakeTests(TestCase):
    def test_actual_contacts_and_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-intake-372.json").read_text())
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],3)
        c=r["literal_unique_contact_inventory"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(109,72,326,326))
        self.assertFalse(c["declared_missing_from_xml"])
        self.assertFalse(c["observed_without_unit_declaration"])
        self.assertEqual(r["strict_schematic"],{"status":"refused","reason":"Missing or duplicate declared unit pins."})
        self.assertEqual(r["strict_board"],r["strict_schematic"])
        self.assertEqual(len(r["pinless_components"]),11)
        self.assertEqual({(p["reference"],p["type"]) for p in r["anonymous_board_pads"]},
                         {(v,"np_thru_hole") for v in ("H2","H4","H7","H9")})
        self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_missing_and_changed_source_refused(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):pinned(tmp)
            (Path(tmp)/next(iter(HASHES))).write_text("changed")
            with self.assertRaisesRegex(ValueError,"byte identity differs"):pinned(tmp)
