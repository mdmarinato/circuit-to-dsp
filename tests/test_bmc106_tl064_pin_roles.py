"""Candidate role match is not a physical device substitution."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc106_tl064_pin_roles import ROOT,SHA
class BMC106TL064PinTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-tl064-pin-roles-985.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8fa1b958522fa5d2582de77974f51d17c148be93edf2555c17fc65d1b308d34d")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_sha256"],SHA)
        self.assertEqual(r["matches"],28)
        self.assertEqual(set(r["manufacturer_14_pin_roles"].values()),set(range(1,15)))
        for i in (1,2):
            self.assertEqual({q["pin"]for q in r["rows"]if q["channel_drawing"]==i},set(range(1,15)))
        self.assertTrue(r["BOM_allows_other_same_pinout_quad"])
        self.assertFalse(r["actual_manufacturer_grade_and_package_assignment_qualified"])
        self.assertFalse(r["actual_electrical_model_qualified"])
