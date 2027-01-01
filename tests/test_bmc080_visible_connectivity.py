"""Review counts and endpoints without guessing fitted bypass or native pins."""
import copy
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_visible_connectivity import ROOT,RESISTORS,DIODES,CAPS,POTS,BJTS,IC,HEADER,verify_inventory


class BMC080VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-visible-connectivity-763.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"33512c723258ce77353ff01a90354451936348d45a1e8dbf11e857b11328d313")
        r=json.loads(raw)
        self.assertEqual(r["component_counts"],{"resistors":22,"diodes":14,"caps":13,"pots":4,"BJTs":4,"opamps":1})
        self.assertEqual(r["reviewed_terminal_incidences_with_Eurorack"],140)
        self.assertEqual(r["explicit_open_opamp_pins"],["1","5","8"])
        self.assertIsNone(r["actual_fitted_bypass_f_each"])
        for side in ("l","r"):
            column=[d for d in r["series_diode_anode_cathode_nodes"] if d[0].startswith(side)]
            self.assertEqual(len(column),7)
            self.assertEqual(column[0][1],"vp")
            self.assertEqual(column[-1][2],"collector_"+side)
            self.assertEqual([d[2]for d in column[:-1]],[d[1]for d in column[1:]])
        self.assertFalse(r["native_pin_net_export_qualified"])
        self.assertFalse(r["native_PCB_ground_fill_continuity_qualified"])

    def test_mutants(self):
        self.assertEqual(verify_inventory(RESISTORS,DIODES,CAPS,POTS,BJTS,IC,HEADER),140)
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,DIODES[:-1],CAPS,POTS,BJTS,IC,HEADER)
        reversed_diode=(DIODES[0][0],DIODES[0][2],DIODES[0][1])
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,(reversed_diode,)+DIODES[1:],CAPS,POTS,BJTS,IC,HEADER)
        changed=copy.deepcopy(BJTS)
        changed["control"]["E"],changed["control"]["C"]=changed["control"]["C"],changed["control"]["E"]
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,DIODES,CAPS,POTS,changed,IC,HEADER)
        altered=list(CAPS);i=next(i for i,c in enumerate(altered)if c[0]=="negative_bulk")
        c=altered[i];altered[i]=(c[0],c[1],c[3],c[2],c[4])
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,DIODES,tuple(altered),POTS,BJTS,IC,HEADER)
        altered=dict(IC);altered["8"]="vp"
        with self.assertRaises(ValueError):
            verify_inventory(RESISTORS,DIODES,CAPS,POTS,BJTS,altered,HEADER)
