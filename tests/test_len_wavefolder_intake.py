import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_wavefolder_intake import HASHES,GIT_HASHES,REVISION,pinned
ROOT=Path(__file__).resolve().parents[1]
class LenWavefolderIntakeTests(TestCase):
    def test_actual_declared_source_inventory_and_original_board_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-intake-346.json").read_text())
        self.assertEqual(r["source_revision"],REVISION);self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES);self.assertEqual(r["native_dependencies"]["reachable_file_count"],1)
        self.assertEqual(r["strict_schematic"]["coverage"],{"components":60,"nets":43,"pin_contacts":172})
        self.assertEqual(r["review_XML"]["declared_missing_from_xml"],[])
        self.assertEqual(r["review_XML"]["observed_without_unit_declaration"],[])
        self.assertEqual(r["strict_board"],{"status":"refused","reason":"Anonymous electrical board pad."})
        self.assertEqual([p["reference"] for p in r["anonymous_board_pads"]],["RV1","RV1","RV2","RV2"])
        self.assertEqual(r["pinless_components"][0]["reference"],"A101")
        self.assertFalse(r["source_certified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_missing_and_changed_source_refused(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):pinned(tmp)
            (Path(tmp)/next(iter(HASHES))).write_text("changed")
            with self.assertRaisesRegex(ValueError,"byte identity differs"):pinned(tmp)
