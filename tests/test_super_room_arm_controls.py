"""Independent archived-control recurrence and fixed receipt."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_controls import ROOT,PROFILES,STEPS,reference

class SuperRoomArmControlsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-controls-825.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"76ad45c18a949e7bd1a847d3a5e7d7af9493eb548056d858e2754060368b26f1")
        r=json.loads(raw)
        self.assertEqual(r["observations"],len(PROFILES)*len(STEPS)*6)
        self.assertEqual(r["exact"],324)
        self.assertEqual(r["clamped_lp_observations"],8)
        self.assertTrue(all(all(row["exact"])for row in r["rows"]))
        self.assertLess(r["max_instructions"],200)
        self.assertFalse(r["source_to_binary_reproducibility_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_zero_table_endpoints_and_feedback(self):
        table=[1.0]*1021+[0.0]*3
        out=reference(table,(1023,1021,1023,1023),(1,))[0]
        self.assertEqual((out[0],out[1],out[3],out[4],out[5]),(0.,0.,0.,0.,0.))
        self.assertLess(out[2],0)
