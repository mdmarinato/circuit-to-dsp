"""Exact original SSI2131 VCO intake and retained strict refusals."""
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from scripts.check_len_vco2131_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned


class LenVCO2131IntakeTests(TestCase):
    def test_exact_original_source_intake(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-intake-508.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"183258c7646d726499a5f402f097e1453ab0fff3316ac7da541af55f4d8e02cd")
        r=json.loads(raw)
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],3)
        c=r["literal_unique_contact_inventory"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(111,87,360,360))
        self.assertFalse(c["declared_missing_from_xml"])
        self.assertFalse(c["observed_without_unit_declaration"])
        for k in ("strict_schematic","strict_board"):self.assertEqual(r[k]["status"],"refused")
        pads=r["anonymous_board_pads"]["inventory"]
        self.assertEqual(sum(x["type"]=="np_thru_hole" for x in pads),4)
        self.assertEqual(sum(x["type"]=="thru_hole" for x in pads),11)
        self.assertTrue(r["author_old_middle_board_suboscillator_refusal"])
        self.assertTrue(r["author_calibration_observation_not_independently_measured"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")

    def test_missing_or_wrong_source_refused(self):
        with TemporaryDirectory() as t:
            p=Path(t)
            with self.assertRaises(ValueError):pinned(p)
            (p/"README.md").write_text("not the pinned source")
            with self.assertRaises(ValueError):pinned(p)
