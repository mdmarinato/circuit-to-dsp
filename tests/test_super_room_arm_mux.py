"""Original ROOM mux uses four legal array indexes in bounded replay."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_mux import ROOT,ARRAY,GPIO,PIN

class SuperRoomArmMuxTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-mux-826.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"97f58167c76f8855316e26d33ca7d212462e6507ff899ca7d3ee9d74050a2c7f")
        r=json.loads(raw)
        self.assertEqual((r["callback_count"],r["out_of_bounds_array_stores"]),(96,0))
        self.assertTrue(r["array_canaries_unchanged"])
        self.assertFalse(r["non_ADC1_side_effects"])
        self.assertFalse(r["actual_GPIO_analog_switch_settling_or_hardware_qualified"])
        for profile in r["rows"]:
            state=profile["initial_mux"]
            for q in profile["callbacks"]:
                self.assertEqual(q["mux_before"],state)
                self.assertEqual(q["store_address"],ARRAY+state*2)
                state=(state+1)%4
                self.assertEqual(q["mux_after"],state)
                self.assertTrue(q["array_in_bounds"])
                self.assertEqual(q["synthetic_GPIO_writes"],[[base+(24 if state>>bit&1 else 40),pin]for bit,(base,pin)in enumerate(zip(GPIO,PIN))])
