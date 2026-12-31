"""Actual translated dual mix preserves high-frequency macro refusals."""
from hashlib import sha256
import json
from collections import Counter
from unittest import TestCase
from scripts.check_len_fx_mix_tl074 import ROOT,deck

class LenFXMixTL074Test(TestCase):
    def test_original_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-mix-tl074-559.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d3c6a90ed63ce930ddaac8a02454da11e2c3d712f2e99e08e06084f4c8cb4db8")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(1620,1484))
        z=[x for x in r["rows"]if x["zero_target"]];nz=[x for x in r["rows"]if not x["zero_target"]]
        self.assertEqual((len(z),sum(x["pass"]for x in z)),(756,756))
        self.assertEqual((len(nz),sum(x["pass"]for x in nz)),(864,728))
        self.assertEqual(Counter(x["frequency_hz"]for x in nz if not x["pass"]),{20000:4,40000:48,60000:84})
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertFalse(r["physical_pot_tracking_verified"]);self.assertFalse(r["exact_packaged_TL074BCN_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_macro_stages_not_ideal_substitutes(self):
        d=deck("MODEL",.5,10000,(1.,0.,0.))
        self.assertIn("Xampone 0 minusone vp vn ampone TL074",d)
        self.assertIn("Xamptwo 0 minustwo vp vn amptwo TL074",d)
        self.assertIn("Routone capone outone 270",d)
