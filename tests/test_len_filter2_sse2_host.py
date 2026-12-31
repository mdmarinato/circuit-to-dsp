"""Explicit SSE2 lane vectorization is separate, exact and not yet portable."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_sse2_host import ROOT,sse2_header

class Filter2SSE2Test(TestCase):
    def test_frozen_raw_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-sse2-host-614.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fc17a1f32de50a8332de1d096e57ffbdec730a4a7a4da4d43275a092bde90c36")
        r=json.loads(raw);self.assertEqual(r["raw_scalar_bit_comparisons"],98304)
        self.assertEqual([v["factor"]for v in r["rows"]],[32,64,128])
        self.assertFalse(r["portable_architecture_qualified"]);self.assertFalse(r["real_time_qualified"])
    def test_independent_lanes_keep_order(self):
        h=sse2_header(128)
        self.assertIn("q<64+(p==0)",h)
        self.assertIn("_mm_add_pd(acc,_mm_mul_pd",h)
        self.assertIn("_mm_loadu_pd(yhist[yi+k].data())",h)
        self.assertIn("#error Experimental SSE2 host requires SSE2",h)
