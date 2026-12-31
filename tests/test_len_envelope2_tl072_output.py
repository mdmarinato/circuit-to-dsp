"""Exact translated TL072 output observations, not physical qualification."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_tl072_output import ROOT,TL072_SHA,VARIANTS,LOADS,FREQS,RAILS

class LenEnvelope2TL072OutputTests(TestCase):
    def test_actual_translated_macro_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-tl072-output-462.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"707310ff463ee0883965cba53a230870f87839c5ac48c8d111b881a2e490ad55")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL072_SHA)
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(len(r["rows"]),len(VARIANTS)*len(LOADS)*len(FREQS)*len(RAILS)*2)
        self.assertTrue(all(v["pass"] for v in r["rows"]))
        for v in r["rows"]:
            self.assertLessEqual(v["error_db"],.1)
            self.assertLessEqual(v["error_deg"],2.)
        self.assertFalse(r["exact_packaged_TL072BCP_qualified"])
        self.assertFalse(r["installed_parts_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
