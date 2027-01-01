"""Preserve complete visible BOM coverage without labeling native PCB data as verified."""
import copy
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc079_visible_connectivity import ROOT,RESISTORS,CAPS,IC,POTS,DIODES,LEDS,HEADER,verify_inventory


class BMC079VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-visible-connectivity-755.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9a23ce592e861cd18729bf60e565345fab5f38993a86470712d8e389b5774d46")
        r=json.loads(raw)
        self.assertEqual(r["reviewed_Eurorack_population_terminal_incidences"],99)
        self.assertEqual((r["resistors"],r["caps"],r["switching_diodes"],r["leds"],r["pot_packages"],r["pot_electrical_sections"]),(20,5,5,3,2,3))
        self.assertEqual(set(r["TL074_numbered_pin_nodes"]),{str(i) for i in range(1,15)})
        self.assertTrue(r["MOTM_numbering_not_visible"])
        self.assertTrue(r["external_jack_numbered_contacts_not_obtained"])
        self.assertTrue(r["PCB_ground_fill_continuity_not_obtained"])
        self.assertFalse(r["native_pin_net_export_qualified"])

    def test_omission_and_same_population_mutations(self):
        self.assertEqual(verify_inventory(RESISTORS,CAPS,IC,POTS,DIODES,LEDS,HEADER),99)
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS[:-1],CAPS,IC,POTS,DIODES,LEDS,HEADER)
        changed=copy.deepcopy(POTS)
        changed["THRESH/2"]["pins"]["2-2"]="gnd"
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,CAPS,IC,changed,DIODES,LEDS,HEADER)
        changed=dict(HEADER)
        changed["X1-3"]="external_vn"
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,CAPS,IC,POTS,DIODES,LEDS,changed)
        changed=dict(IC)
        changed["5"],changed["6"]=changed["6"],changed["5"]
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,CAPS,changed,POTS,DIODES,LEDS,HEADER)
        reverse=CAPS[:-1]+((CAPS[-1][0],CAPS[-1][1],CAPS[-1][3],CAPS[-1][2],True),)
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,reverse,IC,POTS,DIODES,LEDS,HEADER)
