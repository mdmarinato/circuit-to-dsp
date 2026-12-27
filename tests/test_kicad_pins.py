"""Exercise the pin audit even when KiCad is absent."""

from copy import deepcopy
import shutil
import unittest

from circuit2dsp.circuit_graph import parse_netlist
from scripts.check_kicad_pins import ROOT, audit, compare, compare_behavioral, read_orcad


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

    def test_behavioral_orcad_reader_requires_declared_numbered_contacts(self):
        text = ORCAD.replace("R1", "B1").replace(
            "D1 DSI\n  ( 1 /GND )\n  ( 2 /OUT )", "TP1 out\n  ( 1 /GND )"
        )
        reference = read_orcad(text, behavioral=True)
        self.assertEqual(reference["B1"][1], {"1": "IN", "2": "/A"})
        self.assertEqual(reference["TP1"][1], {"1": "/GND"})
        for invalid in (
            text.replace("TP1", "X1"),
            text.replace("  ( 1 /GND )", "  ( 2 /GND )"),
            text.replace("  ( 1 /GND )", "  ( 1 /GND )\n  ( 2 /OUT )"),
            text.replace("  ( 2 /A )\n", ""),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                read_orcad(invalid, behavioral=True)
        with self.assertRaises(ValueError):
            read_orcad(text)  # The generic passive reader still rejects this family.

    def test_behavioral_audit_detects_pin_reversal_and_port_swap(self):
        reference = {
            "B1": ("Signed_output", {"1": "out", "2": "0"}),
            "TP1": ("in", {"1": "in"}),
            "TP2": ("out", {"1": "out"}),
            "TP3": ("0", {"1": "0"}),
        }
        model = {
            "native_pin_nets": {ref: dict(pins) for ref, (_, pins) in reference.items()},
            "native_ports": {
                net: {"reference": ref, "pin": "1", "role": role}
                for net, ref, role in (("in", "TP1", "input"), ("out", "TP2", "output"),
                                       ("0", "TP3", "return"))
            },
            "translated_netlist": "Projected behavioral model\nb1 out 0 v=v(in)\n.end\n",
        }
        compare_behavioral(model, reference, 5)
        wrong_projection = {**model, "translated_netlist":
                            model["translated_netlist"].replace("b1 out 0", "b1 0 out")}
        with self.assertRaisesRegex(ValueError, "Translated behavioral"):
            compare_behavioral(wrong_projection, reference, 5)
        wrong_native = deepcopy(model)
        wrong_native["native_pin_nets"]["B1"] = {"1": "0", "2": "out"}
        with self.assertRaisesRegex(ValueError, "Native behavioral"):
            compare_behavioral(wrong_native, reference, 5)
        wrong_port = deepcopy(model)
        wrong_port["native_ports"]["in"]["reference"] = "TP2"
        with self.assertRaisesRegex(ValueError, "Behavioral port TP1"):
            compare_behavioral(wrong_port, reference, 5)

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_bundled_schematics(self):
        paths = sorted((ROOT / "fixtures/kicad").glob("*.kicad_sch"))
        self.assertTrue({"series_rlc_joined", "sallen_key_swapped", "rc",
                         "feedforward_compressor", "two_reservoir_leveler"} <= {p.stem for p in paths})
        for path in paths:
            with self.subTest(path=path):
                audit(path)
