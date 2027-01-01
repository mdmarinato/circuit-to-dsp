"""Check original and forced archived sandbox delay guard."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_arm_init import ROOT,RING

class SuperRoomArmInitTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-arm-init-832.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"be8693ff998f33540bed01786a73e77985df46371702315fc8fd6b228249f8ce")
        r=json.loads(raw);original,equal,above=r["rows"]
        self.assertEqual(r["guard_limit_ms"],468.75)
        self.assertAlmostEqual(original["total_ms"],404.96099853515625)
        self.assertFalse(original["forced_RAM_delay_values"])
        self.assertTrue(original["returned"])
        self.assertEqual(equal["total_ms"],468.75)
        self.assertTrue(equal["returned"])
        self.assertTrue(above["guard_observed"])
        self.assertFalse(above["returned"])
        for row in r["rows"]:
            self.assertEqual(row["delay_manager"],[RING,15000,0,0,32.,0.])
            self.assertTrue(row["filter_state_exact"])
            self.assertTrue(row["ring_unchanged"])
        self.assertFalse(r["whole_firmware_booted"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
