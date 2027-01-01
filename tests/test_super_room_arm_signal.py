"""Archived ROOM sandbox fixed-control chain with ring and state identity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_signal import ROOT,PROFILES,N,Reference

class SuperRoomArmSignalTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-signal-833.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5664da1b26e85ce299cc17d66aa526ff71d2c1050b354b986600442479475bfa")
        r=json.loads(raw)
        self.assertEqual((r["frames"],r["exact_frames"]),(38048,38048))
        self.assertTrue(r["all_final_rings_exact"])
        self.assertFalse(r["full_firmware_booted"])
        self.assertFalse(r["actual_ADC_DAC_or_realtime_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row,profile in zip(r["rows"],PROFILES):
            self.assertEqual(row["profile"],list(profile))
            self.assertEqual(row["trace_sha256"],row["reference_trace_sha256"])
            self.assertEqual(row["ring_sha256"],row["reference_ring_sha256"])
            self.assertEqual(row["first_differences"],[])
    def test_reference_ring_write_scope(self):
        ref=Reference([512]*1024,(7.13,6.451,32.1,24.88,42.,128.4,164.),.5,-.25,.1,.3)
        ref.tick(100.,0.)
        self.assertEqual(len(ref.writes),7)
        self.assertEqual(ref.idx,N-1)
        self.assertTrue(all(0<=w<N for w,_ in ref.writes))
