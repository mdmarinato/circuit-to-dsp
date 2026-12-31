"""Exact literal graph receipt and deliberate crossing/anchor controls."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_noise_sh_wire_graph import ROOT,geometry,parse

class LenNoiseSHWireGraphTest(TestCase):
    def test_original_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-wire-graph-535.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d1465942f7d86f4b4ad4e526b1bd8d62b5c530eb2ac7a7613313a73dc8112054")
        r=json.loads(raw);g=r["graph"]
        self.assertEqual(sum(x["wire_segments"]for x in g["sheets"]),326)
        self.assertEqual(sum(x["junctions"]for x in g["sheets"]),73)
        self.assertEqual(sum(len(x["unsplit_crossings"])for x in g["sheets"]),55)
        self.assertEqual(g["partition_counts"],{"connected_or_named":61,"explicit_no_connect":17})
        self.assertEqual(sum(len(x["pins"])for x in g["pin_partitions"]),281)
        self.assertEqual(g["wire_only_partitions"],0)
        self.assertEqual(g["repeated_package_pin_partition_conflicts"],[])
        self.assertEqual(g["unmarked_single_pins"],[])
        aliases=sorted(tuple(sorted({l["name"]for l in x["labels"]}))for x in g["pin_partitions"] if len({l["name"]for l in x["labels"]})>1)
        self.assertEqual(aliases,[("+12V","RV-CLOCK-FREQ-1"),("GND","LED-TRIG-C")])
        for flag in ("original_CAD_export_qualified","author_exact_power_library_verified","external_construction_set_board_connectivity_verified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_unsplit_crossing_is_not_joint(self):
        wires=[(0,2,4,2),(2,0,2,4)]
        p,c=geometry(wires,[],[])
        self.assertNotEqual(p.root(("w",0)),p.root(("w",1)))
        self.assertEqual(c,[[2,2]])
        p,c=geometry(wires,[(2,2)],[])
        self.assertEqual(p.root(("w",0)),p.root(("w",1)));self.assertEqual(c,[])
        with self.assertRaisesRegex(ValueError,"Ambiguous anchor"):
            geometry(wires,[],[(2,2)])
    def test_endpoint_T_and_collinear_overlap(self):
        p,c=geometry([(0,2,4,2),(2,2,2,4),(3,2,5,2)],[],[])
        self.assertEqual(len({p.root(("w",i))for i in range(3)}),1);self.assertEqual(c,[])
    def test_unsupported_or_corrupt_legacy_records_refuse(self):
        for s in ("Wire Wire Line\n 0 0 2 2\n","Wire Wire Line\n 0 0 0 0\n","Entry Wire Line\n","Text HLabel 0 0 0 50 Input ~ 0\nX\n","Connection ~ 5 5\nConnection ~ 5 5\n"):
            with self.assertRaises(ValueError):parse(s.encode())
