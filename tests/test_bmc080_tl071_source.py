"""Pin the true TL071 family candidate and preserve unavailable native output."""
import json
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc080_tl071_source import ROOT,ZIP_SHA,MODEL_SHA,PDF_SHA,PRIOR,verified_model


class BMC080TL071SourceTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-tl071-source-765.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"19c8c424e499f02d5d9a584a8fd1a1b8b5a3adb0a879928e38d99a9d6464deca")
        r=json.loads(raw)
        self.assertEqual((r["archive_sha256"],r["model_sha256"],r["datasheet_sha256"],r["prior_receipt_sha256"]),
                         (ZIP_SHA,MODEL_SHA,PDF_SHA,PRIOR))
        self.assertEqual(r["candidate_P_package_pin_roles_match"],{"inverting":2,"noninverting":3,"output":6,"rails":[7,4],"source_open_pins":[1,5,8]})
        self.assertFalse(r["unmodified_engine_probe"]["output_vector_available"])
        self.assertTrue(any("MIF-ERROR" in x for x in r["unmodified_engine_probe"]["engine_diagnostics"]))
        self.assertFalse(r["actual_fitted_manufacturer_and_grade_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as t:
            with self.assertRaises(ValueError):verified_model(t)
