"""Keep KiCad engineering values separate from the SPICE dialect."""

from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from circuit2dsp.circuit_graph import parse_netlist
from circuit2vult.kicad import export_xml, kicad_passive_literal, read_kicad

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/kicad"


class KiCadValues(unittest.TestCase):
    def test_unambiguous_native_values(self):
        for kind, literal, expected in (
            ("R","1M","1meg"),("R","1m","1m"),("R","1Meg","1meg"),
            ("R","2M2","2.2meg"),("R","1MΩ","1meg"),("R","4R7","4.7"),
            ("R","4k7","4.7k"),("R","10 kΩ","10k"),("R","10\u202fkΩ","10k"),
            ("R","12 ohms","12"),("R",".25M",".25meg"),
            ("C","2µF","2u"),("C","2μF","2u"),("C","2uF","2u"),
            ("C","4n7","4.7n"),("C","1M","1meg"),("C","1m","1m"),("C","1","1"),
            ("L","1mH","1m"),("L","1M","1meg"),("L","1H","1"),("L","12uH","12u"),
        ):
            with self.subTest(kind=kind,literal=literal):
                self.assertEqual(kicad_passive_literal(literal,kind),expected)

    def test_wrong_dimension_or_ambiguous_capacitance_is_refused(self):
        for kind,literal in (("R","2uF"),("R","1mH"),("L","1MΩ"),("C","1mH"),
                             ("C","1F"),("C","1f"),("C","2R2"),("L","1 k F"),
                             ("R","10k 1%"),("R","1 M 2"),("R","--1M"),("R","∞"),
                             ("R","1\nM"),("C","2 u F +")):
            with self.subTest(kind=kind,literal=literal), self.assertRaises(ValueError):
                kicad_passive_literal(literal,kind)

    def test_spice_literals_do_not_inherit_kicad_semantics(self):
        for literal, expected in (("1M",.001),("1m",.001),("1Meg",1e6)):
            graph=parse_netlist(f"R1 in out {literal}\nC1 out 0 100p")
            self.assertEqual(graph["components"][0]["value"],expected)

    def test_native_number_and_original_label_survive_xml_import(self):
        design=(FIXTURES/"rc.kicad_sch").read_bytes()
        # This is edited on the owning design before official XML export.
        for label,si in (("1M",1e6),("1m",.001),("2M2",2.2e6),("10 kΩ",1e4)):
            with self.subTest(label=label):
                data=export_xml(design.replace(b'"10k"',f'"{label}"'.encode()))
                graph=read_kicad(data)
                r=next(c for c in graph["components"] if c["id"]=="r1")
                self.assertAlmostEqual(r["value"],si)
                self.assertEqual(r["origin"]["value_label"],label)

    def test_rheostat_uses_the_same_dialect_rules(self):
        root=ET.parse(FIXTURES/"rc_ladder_rheostat_load.xml").getroot()
        value=root.find("components/comp[@ref='RV1']/value")
        value.text="2M2"
        graph=read_kicad(ET.tostring(root))
        vr=next(c for c in graph["components"] if c["kind"]=="vr")
        self.assertAlmostEqual(vr["value"],2.2e6)
        self.assertEqual(vr["origin"]["value_label"],"2M2")

    def test_capacitor_and_inductor_unit_labels_survive_native_export(self):
        for stem, identifier, previous, label, si in (
            ("rc","c1","100n","2µF",2e-6),
            ("rc","c1","100n","1M",1e6),
            ("series_rlc","l1","100m","1mH",1e-3),
            ("series_rlc","l1","100m","2M2",2.2e6),
        ):
            with self.subTest(stem=stem,label=label):
                source=(FIXTURES/f"{stem}.kicad_sch").read_bytes()
                data=export_xml(source.replace(f'"{previous}"'.encode(),f'"{label}"'.encode()))
                graph=read_kicad(data)
                part=next(c for c in graph["components"] if c["id"]==identifier)
                self.assertAlmostEqual(part["value"],si)
                self.assertEqual(part["origin"]["value_label"],label)
