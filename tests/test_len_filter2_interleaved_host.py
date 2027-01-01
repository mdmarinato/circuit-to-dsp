"""History layout changes only indexing; retain exact raw and spectral evidence."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_interleaved_host import ROOT,interleaved_header

class Filter2InterleavedTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-interleaved-host-611.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"46629cf3ed92bc197656d645cff59991a622c67f69b4bb6a71f31fb913a423cf")
        r=json.loads(raw)
        self.assertEqual(r["scalar_bit_comparisons"],98304)
        self.assertEqual([v["factor"]for v in r["rows"]],[32,64,128])
        self.assertFalse(r["performance_measured"]);self.assertFalse(r["real_time_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_contiguous_lanes_keep_order(self):
        for factor in (32,64,128):
            h=interleaved_header(factor)
            self.assertIn("q<64+(p==0)",h)
            self.assertIn("interp[p][q]*xhist[xi+q][j]",h)
            self.assertIn("taps[k]*yhist[yi+k][j]",h)
            self.assertNotIn("xhist[j][xi+q]",h)
