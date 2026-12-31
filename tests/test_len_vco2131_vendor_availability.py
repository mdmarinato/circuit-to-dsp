"""Exact manufacturer archive boundary and actual raw execution refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_vendor_availability import ROOT,ASSETS,PDFS


class LenVCO2131VendorAvailabilityTests(TestCase):
    def test_original_vendor_models_and_refusal(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-vendor-availability-517.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fc29144a257be807e65f0479e00a978cc621db6c4f622ffac4472e5e90d35e8f")
        r=json.loads(raw)
        self.assertEqual(r["datasheet_sha256"],PDFS)
        self.assertEqual(r["assets"],[{"archive":k,"archive_sha256":a,"member":m,"member_sha256":h} for k,(a,m,h) in ASSETS.items()])
        self.assertTrue(r["LM4040C25_PSpice_encrypted"])
        self.assertTrue(r["LM4040C25_TINA_encrypted"])
        self.assertFalse(r["encrypted_models_executed"])
        self.assertEqual([x["mode"] for x in r["raw_logic_model_attempts"]],["native","ps"])
        for x in r["raw_logic_model_attempts"]:
            self.assertEqual(x["observation"]["status"],"refused")
            self.assertTrue(x["observation"]["missing_table_transfer_model"])
            self.assertTrue(x["observation"]["circuit_not_parsed"])
            self.assertFalse(x["observation"]["trace_produced"])
        self.assertFalse(r["actual_logic_model_execution_qualified"])
        self.assertFalse(r["actual_reference_in_circuit_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
