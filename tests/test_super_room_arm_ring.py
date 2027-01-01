"""Archived ROOM ring init and complete legal index cycles."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_ring import ROOT,STARTS,N,BUFFER

class SuperRoomArmRingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-ring-829.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c571c4f8ca5c61473d936459cebe3203fa1314dd54ca6fd06a8356ce32886fff")
        r=json.loads(raw)
        self.assertEqual((r["frames"],r["exact_frames"],r["wraps"]),(60000,60000,4))
        self.assertFalse(r["actual_clock_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row,(wr,idx) in zip(r["rows"],STARTS):
            self.assertEqual(row["init_fields"],[BUFFER,N,wr,idx,32.,0.])
            self.assertTrue(row["buffer_unchanged"])
            self.assertEqual(row["archive_trace_sha256"],row["reference_trace_sha256"])
            self.assertEqual(row["frames"],row["exact_frames"])
