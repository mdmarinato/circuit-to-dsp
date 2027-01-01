"""Original archived dynamic controls and signal scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_dynamic import ROOT,events,RAW_PROFILES,PROFILES

class SuperRoomArmDynamicTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-dynamic-834.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7f7320bf73ff8f6d95c5e1e1cf0025dc3abbdc7298f98700819167951f889f41")
        r=json.loads(raw)
        self.assertEqual((r["frames"],r["exact_frames"]),(26192,26192))
        self.assertEqual((r["control_updates"],r["exact_control_updates"]),(5239,5239))
        self.assertTrue(r["all_final_rings_exact"])
        self.assertFalse(r["actual_timer_phase_or_interrupts_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            self.assertEqual(row["trace_sha256"],row["reference_trace_sha256"])
            self.assertEqual(row["ring_sha256"],row["reference_ring_sha256"])
    def test_schedule(self):
        self.assertEqual(sum(len(events(p[-1],i))for i,p in enumerate(PROFILES)),5239)
        self.assertEqual(events(3001,0)[3000],RAW_PROFILES[1])
        self.assertEqual(events(6,0),{0:RAW_PROFILES[0],5:RAW_PROFILES[0]})
