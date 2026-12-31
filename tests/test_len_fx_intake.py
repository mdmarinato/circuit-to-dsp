"""Exact original Accu-Bell external module source inventory."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_fx_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned

class LenFXIntakeTest(TestCase):
    def test_original_inventory_and_module_boundary(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-intake-549.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"66d55b70361e3572f835aeaf44e2aa90393f04c491c50f8d7a572587457e9d0b")
        r=json.loads(raw);self.assertEqual(r["source_revision"],REVISION);self.assertEqual(r["source_sha256"],HASHES);self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2)
        i=r["literal_unique_contact_inventory"]
        self.assertEqual((i["components"],i["nets"],i["contacts"],i["declared_unit_contacts"]),(66,42,206,206))
        self.assertEqual(i["explicitly_excluded_refs"],["A2","H1","H3","H5"])
        for k in ("strict_schematic","strict_board"):
            self.assertEqual(r[k]["status"],"refused")
        self.assertEqual([a["pin"]for a in r["external_ABE01_declared_terminals"]],list(range(1,14)))
        self.assertEqual(r["external_ABE01_declared_terminals"][-1]["net"],"+8V")
        self.assertEqual(r["external_ABE01_declared_terminals"][10]["net"],"ABE-IN")
        self.assertFalse(r["external_DSP_implementation_available_in_reviewed_assets"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_absent_or_wrong_source_refused(self):
        with TemporaryDirectory()as t:
            d=Path(t)
            with self.assertRaises(ValueError):pinned(d)
            (d/"README.md").write_text("wrong source")
            with self.assertRaises(ValueError):pinned(d)
