"""Revision 2 visible inventory preserves unshown OTA pins and package remap."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_visible_connectivity import ROOT

class BMC053VisibleTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-visible-connectivity-930.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f1ebd408e1f1dfca791cfb7919904b03def98e19afa185a88f53406a1ddcef43")
        r=json.loads(raw)
        self.assertEqual(r["visible_logical_terminal_incidences"],215)
        self.assertEqual(r["resistor_population"],{"10":2,"470":4,"1000":3,"10000":2,"47000":2,"100000":23,"330000":2})
        self.assertEqual(r["capacitor_population"]["1e-08"],8)
        self.assertEqual(r["OTA_unshown_internal_buffer_pins"],[7,8,9,10])
        self.assertEqual(r["explicit_open_OTA_diode_bias_pins"],[2,15])
        self.assertFalse(r["actual_TL074_package_assignment_or_OTA_unshown_pins_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
