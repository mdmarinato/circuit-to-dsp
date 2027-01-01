"""Lossless candidate AC evidence, documentary alternatives and retained refusals."""
import gzip
import json
from collections import Counter
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_tl074_input import ROOT,PRIOR,TL074_SHA
from scripts.check_schematic_test_cases import validate_packed_evidence


class BMC075TL074InputTest(TestCase):
    def test_receipt(self):
        name="database/source-revision-audits/bmc075-tl074-input-744.json"
        raw=(ROOT/name).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2eb3b82dbee21bc012cde22eabe6301aceacbcb39767d158909f529df6fa5b26")
        summary=json.loads(raw);path=summary["full_receipt_path"]
        validate_packed_evidence([name,path],ROOT,"BMC075 test")
        r=json.loads(gzip.decompress((ROOT/path).read_bytes()))
        self.assertEqual((r["prior_receipt_sha256"],r["model_sha256"]),(PRIOR,TL074_SHA))
        self.assertEqual((r["passes"],len(r["rows"])),(318,512))
        self.assertEqual(Counter(x["frequency_hz"]for x in r["rows"]if not x["pass"]),
                         {1000:18,5000:44,10000:44,20000:44,40000:44})
        self.assertEqual((r["prior_21_ideal_numeric_refusals_retained"],r["prior_grounded_wiper_refusals_retained"]),(21,32))
        self.assertIsNone(r["actual_fitted_feedback_cap_f"])
        self.assertTrue(r["12v_is_extrapolation_diagnostic"])
        self.assertFalse(r["original_POLY_engine_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
