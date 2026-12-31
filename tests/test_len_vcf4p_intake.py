"""Original SSI2140 native intake and declared alternatives retained."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_vcf4p_intake import ROOT,HASHES,GIT_HASHES,REVISION,pinned


class LenVCF4PIntakeTests(TestCase):
    def test_exact_intake(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-intake-519.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1068aefd385e97ed84a3b076f9197f59ee7cdd1cb93536d417e526406d328597")
        r=json.loads(raw);c=r["literal_unique_contact_inventory"]
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_git_blob_sha1"],GIT_HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2)
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(74,48,198,198))
        self.assertFalse(c["declared_missing_from_xml"])
        self.assertFalse(c["observed_without_unit_declaration"])
        for k in ("strict_schematic","strict_board"):self.assertEqual(r[k]["status"],"refused")
        pads=r["anonymous_board_pads"]["inventory"]
        self.assertEqual(sum(x["type"]=="np_thru_hole" for x in pads),4)
        self.assertEqual(sum(x["type"]=="thru_hole" for x in pads),8)
        self.assertTrue(r["author_R31_scaling_variation_unresolved"])
        self.assertTrue(r["author_RV9_RV10_trim_or_fixed_resistor_alternative"])
        self.assertTrue(r["author_filter_capacitor_selection_alternatives"])
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_pinned_input_refusal(self):
        with TemporaryDirectory() as t:
            p=Path(t)
            with self.assertRaises(ValueError):pinned(p)
            (p/"README.md").write_text("not original")
            with self.assertRaises(ValueError):pinned(p)
