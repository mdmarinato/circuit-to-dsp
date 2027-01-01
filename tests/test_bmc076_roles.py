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
