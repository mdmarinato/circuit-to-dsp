"""Actual original C SVF host confirms its independent nonfused recurrence."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_source_svf import ROOT

class SuperRoomSourceSvfTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-source-svf-831.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d5378af77a9343d1d36732f25f2df8f0fa0cb976fcd65ec75c00460d58267e7f")
        r=json.loads(raw)
        self.assertEqual((r["frames"],r["source_exact_frames"]),(1728,1728))
        self.assertEqual(r["source_matches_archived_formula_frames"],1132)
        self.assertEqual(r["init_exact_profiles"],27)
        self.assertFalse(r["stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            self.assertTrue(row["init_matches_nonfused"])
            self.assertEqual(row["source_trace_sha256"],row["nonfused_reference_trace_sha256"])
