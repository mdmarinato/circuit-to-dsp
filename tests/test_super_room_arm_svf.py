"""Retain archived fused finite SVF trajectory and explicit non-stability."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_svf import ROOT,PROFILES,SIGNALS,STEPS,init_coefficients,update

class SuperRoomArmSvfTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-svf-830.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"331c533f2bdc9d7c7f583170b49ebd4065c615f8f5fd9fa27a342ea7249146e3")
        r=json.loads(raw)
        self.assertEqual((r["frames"],r["exact_frames"]),(len(PROFILES)*len(SIGNALS)*STEPS,1728))
        self.assertEqual(r["nonfused_formula_exact_frames"],1132)
        self.assertGreater(r["peak_archived_signal_state_counts"],1e15)
        self.assertFalse(r["source_host_executed"])
        self.assertFalse(r["stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            self.assertEqual(row["archive_trace_sha256"],row["reference_trace_sha256"])
    def test_forced_q_guard_and_recurrence(self):
        self.assertEqual(init_coefficients(8000.,.25,"archived"),(8000.,1.,2.))
        self.assertEqual(update(1.,(0.,)*5+(8000.,1.,2.),"archived"),(0.,1.,1.,1.,0.,8000.,1.,2.))
