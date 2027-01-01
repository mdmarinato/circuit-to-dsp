"""Archived timer-handler synthetic DAC writes and active-state evidence."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_tim2 import ROOT,FRAMES

class SuperRoomArmTim2Tests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-tim2-837.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"939a545ee5fe69eaf2cb769b7222ab152227c525af21993f5fc5e186feeac770")
        r=json.loads(raw)
        self.assertEqual((r["callbacks"],r["exact_callbacks"]),(FRAMES,4096))
        self.assertEqual((r["active_callbacks"],r["inactive_callbacks"]),(1024,3072))
        self.assertEqual(r["exact_DAC_codes"],1024)
        self.assertEqual(r["exact_active_sandbox_state_frames"],1024)
        self.assertEqual(r["MMIO_trace_sha256"],r["reference_MMIO_trace_sha256"])
        self.assertTrue(r["final_ring_exact"])
        self.assertLess(r["max_instructions"],2000)
        self.assertFalse(r["actual_timer_DWT_ADC_DAC_hardware_executed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
