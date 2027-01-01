"""Portable JS candidate exact archived ROOM trace identity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_portable_js import ROOT,JS

class SuperRoomPortableJsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-portable-js-836.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c986e2707b8297a6aeac94059abc845efd6ed608de22bab1d87bd0dc08946e61")
        r=json.loads(raw)
        self.assertEqual(r["candidate_source_sha256"],sha256(JS.encode()).hexdigest())
        self.assertEqual((r["frames"],r["exact_trace_frames"]),(64240,64240))
        self.assertTrue(r["all_rings_exact"])
        self.assertFalse(r["Vult_or_plugin_qualified"])
        self.assertFalse(r["actual_realtime_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            self.assertEqual(row["js_trace_sha256"],row["archived_trace_sha256"])
            self.assertEqual(row["js_ring_sha256"],row["archived_ring_sha256"])
