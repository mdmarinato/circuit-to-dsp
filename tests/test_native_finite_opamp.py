"""Qualify an explicit finite model on the authored native active-filter route."""
from hashlib import sha256
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

import numpy as np

from circuit2dsp.opamp import DominantPole
from circuit2vult.automatic import convert
from circuit2vult.kicad import KiCadConversionBlocked, export_xml, read_kicad
from scripts.report_rc_fidelity import errors, impulse
from scripts.spice_decks import ac_responses

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/kicad"
MODEL = DominantPole(100000, 1000000)
# Authored directly from the documented test circuit, not from the XML parser
# or DominantPole.reference(). The ideal buffer following the pole has zero
# output resistance, consistent with the declared small-signal model.
REFERENCE = """.netlist
Ra in ra 10000
Rb ra sense 10000
Cf ra out 20n
Cg sense 0 5n
Eol raw 0 sense out 100000
Rp raw pole 1000
Cp pole 0 0.000015915494309189535
Eoutput out 0 pole 0 1
.end
"""


@unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
class NativeFiniteOpAmpTests(unittest.TestCase):
    def test_native_xml_and_schematic_match_independent_finite_reference(self):
        original = FIXTURES / "sallen_key.kicad_sch"
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            native = root / "source.xml"
            native.write_bytes(export_xml(original.read_bytes()))
            for design, input_kind in ((original, "kicad"), (native, "kicad_xml")):
                output = root / (input_kind + "-out")
                report = convert(design, output, opamp=MODEL)
                self.assertEqual(report["status"], "passed")
                self.assertEqual(report["input_kind"], input_kind)
                self.assertEqual(report["input_sha256"], sha256(design.read_bytes()).hexdigest())
                self.assertEqual(report["hardware"], "not_run")
                self.assertEqual(report["measurement"]["opamp"]["pole_hz"], 10)
                self.assertEqual(report["measurement"]["sample_rate_hz"], 48000)
                amp = next(p for p in report["graph"]["components"] if p["id"].upper() == "O1")
                self.assertEqual(amp["origin"]["pin_nets"]["1"], amp["origin"]["pin_nets"]["2"])
                self.assertNotEqual(amp["origin"]["pin_nets"]["2"], amp["origin"]["pin_nets"]["3"])
            first = (root / "kicad-out" / "Circuit.vult").read_bytes()
            self.assertEqual(first, (root / "kicad_xml-out" / "Circuit.vult").read_bytes())
            impulse_response, _ = impulse(first.decode())
            audio_hz = np.geomspace(20, 20000, 64)
            mapped_hz = (48000 / np.pi) * np.tan(np.pi * audio_hz / 48000)
            response = np.exp(-2j * np.pi * audio_hz[:, None]
                              * np.arange(len(impulse_response)) / 48000) @ impulse_response
            wrong_bandwidth = REFERENCE.replace("0.000015915494309189535", "0.00015915494309189535")
            references = ac_responses({"nominal": REFERENCE, "wrong": wrong_bandwidth}, mapped_hz)
            right = errors(response, np.asarray(references["nominal"]))
            wrong = errors(response, np.asarray(references["wrong"]))
            self.assertLess(right["max_gain_db"], 1e-4, right)
            self.assertLess(right["max_phase_deg"], 1e-3, right)
            self.assertGreater(wrong["max_phase_deg"], 0.1, wrong)

    def test_swapped_feedback_does_not_create_output(self):
        with TemporaryDirectory() as temporary:
            target = Path(temporary) / "rejected"
            with self.assertRaisesRegex(ValueError, "(?i)feedback"):
                convert(FIXTURES / "sallen_key_swapped.kicad_sch", target, opamp=MODEL)
            self.assertFalse(target.exists())

    def test_physical_name_does_not_select_a_finite_model(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = export_xml((FIXTURES / "sallen_key.kicad_sch").read_bytes())
            replaced = source.replace(b"<value>IdealOpAmp</value>", b"<value>LM741</value>")
            self.assertNotEqual(replaced, source)
            xml = root / "physical-name.xml"
            xml.write_bytes(replaced)
            target = root / "rejected"
            with self.assertRaisesRegex(ValueError, "explicit IdealOpAmp"):
                convert(xml, target, opamp=MODEL)
            self.assertFalse(target.exists())


    def test_explicit_library_contradiction_refuses_conversion(self):
        source = export_xml((FIXTURES / "sallen_key.kicad_sch").read_bytes())
        normal = read_kicad(source)
        root = ET.fromstring(source)
        all_parts = root.find("libparts")
        amplifier = all_parts.find("libpart[@lib='Fixture'][@part='IdealOpAmp']")
        unrelated = ET.SubElement(all_parts, "libpart", {"lib": "Other", "part": "IdealOpAmp"})
        ET.SubElement(ET.SubElement(unrelated, "pins"), "pin",
                      {"num": "4", "type": "power_in", "name": "V+"})
        self.assertEqual(normal, read_kicad(ET.tostring(root)))

        cases = (
            ({"num": "4", "type": "input", "name": "extra"}, "three-pin ideal amplifier"),
            ({"num": "4", "type": "power_in", "name": "V+"}, "O1 declares a supply pin"),
        )
        for declaration, expected in cases:
            with self.subTest(declaration=declaration), TemporaryDirectory() as temporary:
                added = ET.SubElement(amplifier.find("pins"), "pin", declaration)
                altered = ET.tostring(root)
                amplifier.find("pins").remove(added)
                path = Path(temporary) / "altered.xml"
                path.write_bytes(altered)
                target = Path(temporary) / "no-export"
                with self.assertRaisesRegex(KiCadConversionBlocked, expected) as caught:
                    convert(path, target, opamp=MODEL)
                self.assertEqual(caught.exception.diagnostic["code"], "unsupported_ideal_amplifier_pins")
                self.assertEqual(caught.exception.diagnostic["reference"], "O1")
                self.assertFalse(target.exists())

    def test_matching_library_can_be_omitted_in_legacy_typed_xml(self):
        root = ET.fromstring(export_xml((FIXTURES / "sallen_key.kicad_sch").read_bytes()))
        renamed = {"-_2": "-", "+_3": "+"}
        for node in root.findall("nets/net/node[@ref='O1']"):
            function = node.get("pinfunction", "")
            if function in renamed:
                node.set("pinfunction", renamed[function])
        expected = read_kicad(ET.tostring(root))
        root.remove(root.find("libparts"))
        self.assertEqual(expected, read_kicad(ET.tostring(root)))
