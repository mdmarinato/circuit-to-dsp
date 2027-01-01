"""Review all visible terminal incidences without guessing TL074 unit membership."""
import copy
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc086_visible_connectivity import ROOT,RES,CAPS,UNITS,POTS,DIODES,HEADER,verify_inventory


class BMC086VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-visible-connectivity-779.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a8dd8960be2bb83c65f07665abf17c8661dc7cb9d220e3a690701c092f29ee69")
        r=json.loads(raw)
        self.assertEqual(r["component_counts"],{"TL074_packages":2,"caps":12,"diodes":32,"pots":3,"resistors":13})
        self.assertEqual(r["reviewed_logical_terminal_incidences_with_Eurorack"],161)
        for c in range(1,5):
            column=[d for d in r["diode_anode_cathode_nodes"]if d[0].startswith(f"column{c}_")]
            self.assertEqual(len(column),8)
            self.assertEqual(column[3][2],f"tap{c}")
            self.assertEqual(column[4][1],f"tap{c}")
        self.assertTrue(r["actual_package_membership_unknown"])
        self.assertTrue(r["native_header_numbers_not_obtained"])
        self.assertFalse(r["native_pin_net_export_qualified"])

    def test_mutants(self):
        self.assertEqual(verify_inventory(RES,CAPS,UNITS,POTS,DIODES,HEADER),161)
        with self.assertRaises(ValueError):verify_inventory(RES,CAPS,UNITS,POTS,DIODES[:-1],HEADER)
        changed=copy.deepcopy(UNITS)
        changed["buffer3"]["9"]="gnd"
        with self.assertRaises(ValueError):verify_inventory(RES,CAPS,changed,POTS,DIODES,HEADER)
        changed=copy.deepcopy(POTS);changed["RES"]["pins"]["3"]="out"
        with self.assertRaises(ValueError):verify_inventory(RES,CAPS,UNITS,changed,DIODES,HEADER)
        changed=list(CAPS);i=next(i for i,c in enumerate(changed)if c[0]=="output_coupling")
        c=changed[i];changed[i]=(c[0],c[1],c[3],c[2],c[4])
        with self.assertRaises(ValueError):verify_inventory(RES,tuple(changed),UNITS,POTS,DIODES,HEADER)
        with self.assertRaises(ValueError):verify_inventory(RES,CAPS,UNITS,POTS,DIODES,HEADER[:-1]+["gnd"])
