"""Preserve vendor identity and original model engine refusal."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc094_tl084_source import ROOT, PRIOR, ZIP_SHA, MODEL_SHA, PDF_SHA, verified_model


class BMC094TL084SourceTest(TestCase):
    def test_receipt_and_missing_source(self):
        raw = (ROOT / "database/source-revision-audits/bmc094-tl084-source-712.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "ec7b7530015df986f1fd2c9ec7e21b874231bcff782265cd6a1f6e9860b4d5cb")
        r = json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["archive_sha256"],r["model_sha256"],r["datasheet_sha256"]),
                         (PRIOR,ZIP_SHA,MODEL_SHA,PDF_SHA))
        self.assertEqual(r["visible_pin_roles_match"], {"buffer":[2,3,1],"inverter":[13,12,14],"rails":[4,11]})
        probe = r["unmodified_engine_probe"]
        self.assertFalse(probe["output_vector_available"])
        self.assertTrue(any("MIF-ERROR" in v and "$poly$" in v for v in probe["engine_diagnostics"]))
        self.assertFalse(r["actual_fitted_manufacturer_and_grade_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                verified_model(temp)
