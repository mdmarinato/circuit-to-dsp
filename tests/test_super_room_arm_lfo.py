"""Preserve archived LFO raw/output/phase and unsigned conversion boundary."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_lfo import ROOT,reference,PROFILES,STEPS

class SuperRoomArmLfoTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-lfo-828.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"76bfbd21ba239dcebbb228f1fa23606441a6803396204a8d37b81fcd26e7175a")
        r=json.loads(raw)
        self.assertEqual((r["frames"],r["exact_frames"]),(len(PROFILES)*STEPS,16384))
        self.assertEqual(r["phase_wraps"],2)
        self.assertEqual(r["source_return_conversion_out_of_range_frames"],2149)
        self.assertFalse(r["original_source_negative_one_cast_executed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        for row in r["rows"]:
            self.assertEqual(row["archive_trace_sha256"],row["reference_trace_sha256"])
            self.assertEqual(row["frames"],row["exact_frames"])
    def test_zero_lookup_and_wrap(self):
        self.assertEqual(reference([0]*1024,0,0.,0),(0,-1.,0,0,0))
        raw,out,inc,phase,ret=reference([512]*1024,0xffffffff,1.,0)
        self.assertEqual(phase,inc-1)
        self.assertEqual((raw,out,ret),(512,0.,0))
