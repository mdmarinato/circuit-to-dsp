"""Translated six-section stock line candidate keeps original guarded refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_line_candidate import ROOT,TL074_SHA
class BMC054LineCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-line-candidate-920.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"473a6eac7362cb6cd95149b2d6a93ab5f5513c3de8411c66bb039ce4c046846f")
        r=json.loads(raw)
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_count"],r["observation_passes"]),(252,204,2016,1852))
        self.assertEqual(sum(not q["pass"]for q in r["rows"]),48)
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_shared_package_headphone_and_board_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
