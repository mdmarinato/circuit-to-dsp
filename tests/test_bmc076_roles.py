from unittest import TestCase
from scripts import check_bmc076_roles as r


class Roles(TestCase):
    def test_drawing_and_bom_are_distinct(self):
        row = r.visible()
        self.assertEqual((len(row["resistors"]), row["unplaced_BOM_1k"]), (21, 1))
        self.assertEqual((len(row["capacitors"]), len(row["anode_to_cathode"]), len(row["jacks"])), (5, 7, 7))
        self.assertEqual([i for i, port in enumerate(r.CMOS, 1) if port == "logic0"], [1, 5, 8])
        self.assertEqual([i for i, port in enumerate(r.TL, 1) if port == "ref"], [2, 6, 9, 13])
        self.assertEqual(r.HEADER, ("raw_vn",)*2+("gnd",)*6+("raw_vp",)*2)
        self.assertFalse(row["native_graph_verified"])

    def test_alternatives_and_bad_controls(self):
        self.assertEqual(len(r.candidates()["logic_candidates"]), 6)
        for pin in (5, 8, 10, 14):
            ports = list(r.CMOS)
            ports[pin-1] = "unconnected"
            with self.assertRaises(ValueError):
                r.candidates(ports)
        with self.assertRaises(ValueError):
            r.candidates(quad=r.TL[::-1])
