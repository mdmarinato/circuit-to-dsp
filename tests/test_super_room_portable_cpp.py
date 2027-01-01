"""Portable C++ exact original archived trace and ring hash qualification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_portable_cpp import ROOT,CPP

class SuperRoomPortableCppTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-portable-cpp-835.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"14cd012b7fde81750046718516d965c532859aac5f6440b38b8052678cafca7f")
        r=json.loads(raw)
        self.assertEqual(r["candidate_source_sha256"],sha256(CPP.encode()).hexdigest())
        self.assertEqual((r["frames"],r["exact_trace_frames"]),(64240,64240))
        self.assertTrue(r["all_rings_exact"])
        self.assertFalse(r["Vult_or_plugin_qualified"])
        self.assertFalse(r["actual_realtime_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            self.assertEqual(row["cpp_trace_sha256"],row["archived_trace_sha256"])
            self.assertEqual(row["cpp_ring_sha256"],row["archived_ring_sha256"])
