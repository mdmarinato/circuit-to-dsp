"""Primary manufacturer identity is not the installed power regulator."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_fx_regulator_evidence import ROOT,PDF_SHA,orderable_nominal

class LenFXRegulatorEvidenceTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-regulator-evidence-554.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"72a2b50b85e110053fee697b3e3289b9abcba54fd89902b4f015dc032d16ce7b")
        r=json.loads(raw);self.assertEqual(r["manufacturer_datasheet_sha256"],PDF_SHA)
        self.assertEqual(r["manufacturer_orderable_nominal_output_V"],{"MC7805ACTG":5.,"MC7808CTG":8.})
        self.assertEqual(r["source_BOM_MPN"],"MC7805ACTG");self.assertEqual(r["source_net"],"+8V")
        self.assertEqual(r["documentary_nameplate_delta_V"],3.)
        self.assertTrue(r["literal_BOM_nominal_output_conflicts_with_source_net_and_description"])
        self.assertTrue(r["distributor_range_is_not_primary_module_qualification"])
        self.assertEqual(r["original_external_ABE_datasheet_HTTP_status"],403)
        self.assertFalse(r["source_installed_regulator_verified"]);self.assertFalse(r["actual_regulation_and_module_load_qualified"])
    def test_wrong_primary_document_refused(self):
        with TemporaryDirectory()as t:
            f=Path(t)/"wrong.pdf";f.write_bytes(b"not manufacturer document")
            with self.assertRaisesRegex(ValueError,"datasheet differs"):orderable_nominal(f)
