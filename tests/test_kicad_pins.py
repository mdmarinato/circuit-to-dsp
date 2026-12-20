"""Exercise the pin audit even when KiCad is absent."""

import shutil
import unittest

from circuit2dsp.circuit_graph import parse_netlist
from scripts.check_kicad_pins import ROOT, audit, compare, read_orcad


ORCAD = """( { EESchema Netlist Version 1.1 created today }
 ( /a $noname R1 3k3
  ( 1 IN )
  ( 2 /A )
 )
 ( /b $noname R2 10k
  ( 1 /A )
  ( 2 /B )
 )
 ( /c $noname C1 5n
  ( 1 /B )
  ( 2 /OUT )
 )
 ( /d $noname D1 DSI
  ( 1 /GND )
  ( 2 /OUT )
 )
)
*
"""
NETLIST = """D1 out 0 DSI
C1 y out 5n
R1 in x 3.3k
R2 x y 10k
"""


class PinAuditTests(unittest.TestCase):
    def test_renamed_nodes_and_reordered_parts(self):
        compare(parse_netlist(NETLIST), read_orcad(ORCAD))

    def test_wrong_numbered_pins_splits_and_merges(self):
        for original, changed in (
            ("D1 out 0", "D1 0 out"),
            ("R2 x y", "R2 y x"),
            ("R2 x y", "R2 z y"),
            ("C1 y out", "C1 x out"),
            (" x ", " out "),
        ):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "Pin connectivity"):
                compare(parse_netlist(NETLIST.replace(original, changed)), read_orcad(ORCAD))

    def test_identifiers_models_and_tiny_values(self):
        for old, new in (("R1", "R3"), ("DSI", "DGE"), ("5n", "6n")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                compare(parse_netlist(NETLIST.replace(old, new)), read_orcad(ORCAD))
        graph = parse_netlist(NETLIST)
        graph["components"][1]["value"] *= 1.000001
        with self.assertRaisesRegex(ValueError, "C1 value"):
            compare(graph, read_orcad(ORCAD))

    def test_incomplete_or_duplicate_orcad_records(self):
        for broken in (ORCAD[:-3], ORCAD.replace("R2", "R1"), ORCAD.replace("2 /B", "1 /B"),
                       ORCAD.replace("  ( 2 /B )\n", "")):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                read_orcad(broken)

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_bundled_schematics(self):
        paths = sorted((ROOT / "fixtures/kicad").glob("*.kicad_sch"))
        self.assertTrue({"series_rlc_joined", "sallen_key_swapped", "rc"} <= {p.stem for p in paths})
        for path in paths:
            with self.subTest(path=path):
                audit(path)
