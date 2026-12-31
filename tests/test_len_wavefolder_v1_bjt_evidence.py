"""Historical v1 exact transistor part and pin evidence, no guessed device model."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_bjt_evidence import ROOT,PRIOR_SHA,BOARD_SHA

class LenWavefolderV1BJTEvidenceTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-bjt-evidence-584.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"34f7cef9ce249a51b6a13ab9a5e5716879b5d8ab160f9a12338b1a9121dc21b2")
        r=json.loads(raw);self.assertEqual(r["historical_V2_manufacturer_receipt_sha256"],PRIOR_SHA);self.assertEqual(r["original_v1_board_receipt_sha256"],BOARD_SHA)
        p=r["original_v1_numbered_transistor_pads"];self.assertEqual(len(p),8)
        self.assertEqual(sum(x["exact_MPN"]=="2N3906TAR"for x in p),4)
        self.assertEqual(sum(x["exact_MPN"]=="2N3904 PBFREE"for x in p),4)
        self.assertEqual(sum(len(x["pads"])for x in p),24)
        self.assertTrue(r["historical_search_not_new_live_availability_claim"])
        self.assertFalse(r["prior_documented_model_search"]["candidate_used"])
        self.assertFalse(r["actual_transistor_model_qualified"]);self.assertFalse(r["installed_transistor_orientation_verified"])
