"""Check native KiCad pin assignments independently of the vector PDF reader."""

from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from circuit2dsp.converter import ROOT
from circuit2vult.automatic import convert
from circuit2vult.kicad import export_xml, read_kicad

KICAD = ROOT / "fixtures/kicad"
RC = b"""<export>
<design><sheet number="1" name="/"/></design>
<components>
  <comp ref="C1"><value>100n</value><libsource part="C"/></comp>
  <comp ref="R1"><value>10k</value><libsource part="R"/></comp>
</components>
<nets>
  <net name="/GND"><node ref="C1" pin="2" pintype="passive"/></net>
  <net name="/OUT"><node ref="C1" pin="1" pintype="passive"/>
                   <node ref="R1" pin="2" pintype="passive"/></net>
  <net name="/IN"><node ref="R1" pin="1" pintype="passive"/></net>
</nets></export>"""


DUPLICATE_RC_VALUES = tuple(
    RC.replace(b"<value>10k</value>", payload)
    for payload in (
        b"<value>10k</value><value>100k</value>",
        b"<value>100k</value><value>10k</value>",
        b"<value>10k</value><value>10k</value>",
    )
)

MALFORMED_RC_SCALARS = (
    *((xml, "ambiguous_value", "more than one direct KiCad value") for xml in DUPLICATE_RC_VALUES),
    (RC.replace(b"<value>10k</value>", b"<value>10k<other/>100k</value>"),
     "invalid_value", "nested markup in its KiCad value"),
    *((RC.replace(b'<libsource part="R"/>', sources),
       "ambiguous_libsource", "more than one direct KiCad library source")
      for sources in (b'<libsource part="R"/><libsource part="C"/>',
                      b'<libsource part="C"/><libsource part="R"/>',
                      b'<libsource part="R"/><libsource part="R"/>')),
)

BRIDGE = b"""<export>
<design><sheet number="1" name="/"/></design>
<components>
  <comp ref="R1"><value>2k2</value><libsource part="R"/></comp>
  <comp ref="R2"><value>10k</value><libsource part="R"/></comp>
  <comp ref="R3"><value>4k7</value><libsource part="R"/></comp>
  <comp ref="D1"><value>DSCHOTTKY</value><libsource part="D_Schottky"/></comp>
</components>
<nets>
  <net name="/IN"><node ref="R1" pin="1" pintype="passive"/></net>
  <net name="/MID"><node ref="R1" pin="2" pintype="passive"/>
                   <node ref="R2" pin="1" pintype="passive"/>
                   <node ref="D1" pin="2" pinfunction="A" pintype="passive"/></net>
  <net name="/OUT"><node ref="R2" pin="2" pintype="passive"/>
                   <node ref="R3" pin="1" pintype="passive"/>
                   <node ref="D1" pin="1" pinfunction="K" pintype="passive"/></net>
  <net name="/GND"><node ref="R3" pin="2" pintype="passive"/></net>
</nets></export>"""


class KiCadImportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)

    def test_xml_export_and_independent_pdf_check(self):
        xml = self.work / "input.xml"
        xml.write_bytes(RC)
        direct = convert(xml, self.work / "native")
        pdf = convert(KICAD / "rc.pdf", self.work / "vector", xml)
        self.assertEqual(direct["status"], "passed")
        self.assertEqual(pdf["reference"]["kind"], "kicad_xml")
        self.assertEqual(pdf["reference"]["status"], "matched")
        self.assertEqual(direct["graph"]["components"][0]["origin"]["pin_nets"],
                         {"1": "/OUT", "2": "/GND"})
        xml.write_bytes(RC.replace(b"10k", b"11k"))
        with self.assertRaisesRegex(ValueError, "R1 value"):
            convert(KICAD / "rc.pdf", self.work / "wrong", xml)
        self.assertFalse((self.work / "wrong").exists())

    def test_incomplete_or_ambiguous_xml_cannot_be_exported(self):
        for invalid in (
            RC.replace(b'pin="2"', b'pin="1"'),
            RC.replace(b'<node ref="R1" pin="2" pintype="passive"/>', b''),
            RC.replace(b'part="R"', b'part="Fuse"'),
            RC.replace(b'/IN', b'/out'),
            RC.replace(b'</comp>', b'<property name="dnp"/></comp>'),
            RC.replace(b'</design>', b'<sheet/></design>'),
            RC[:-5],
        ):
            with self.subTest(xml=invalid), self.assertRaises(ValueError):
                read_kicad(invalid)

    def test_malformed_native_scalars_never_write_cli_artifacts(self):
        xml = self.work / "duplicate-value.xml"
        out = self.work / "output"
        for invalid, code, message in MALFORMED_RC_SCALARS:
            with self.subTest(code=code, xml=invalid):
                xml.write_bytes(invalid)
                with self.assertRaisesRegex(ValueError, "R1 has " + message):
                    convert(xml, out)
                self.assertFalse(out.exists())

    def test_schottky_bridge_compares_polarity_before_export(self):
        xml = self.work / "bridge.xml"
        xml.write_bytes(BRIDGE)
        reference = ROOT / "examples/diode_bridge_arm.cir"
        result = convert(xml, self.work / "bridge", reference)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["analysis"], "dc_tran")
        diode = result["graph"]["components"][-1]
        self.assertEqual(diode["origin"]["pin_nets"], {"1": "/OUT", "2": "/MID"})
        nodes = result["reference"]["nodes"]
        self.assertEqual([(pin["role"], nodes[pin["node"]]) for pin in diode["pins"]],
                         [("anode", "a"), ("cathode", "out")])
        anode = b'pin="2" pinfunction="A"'
        cathode = b'pin="1" pinfunction="K"'
        xml.write_bytes(BRIDGE.replace(anode, b"TEMP").replace(cathode, anode).replace(b"TEMP", cathode))
        with self.assertRaisesRegex(ValueError, "D1 pin anode"):
            convert(xml, self.work / "reversed", reference)
        self.assertFalse((self.work / "reversed").exists())

    def test_diode_models_and_pin_evidence(self):
        for symbol, model in ((b"D", b"DSI"), (b"D_Small", b"DGE"), (b"LED_Small", b"DRED")):
            graph = read_kicad(BRIDGE.replace(b"D_Schottky", symbol).replace(b"DSCHOTTKY", model))
            self.assertEqual(graph["components"][-1]["literal"], model.decode().lower())
        for invalid in (
            BRIDGE.replace(b'pinfunction="K"', b'pinfunction="A"'),
            BRIDGE.replace(b'pinfunction="A"', b''),
            BRIDGE.replace(b"DSCHOTTKY", b"1N5819"),
            BRIDGE.replace(b"DSCHOTTKY", b"DSI"),
            BRIDGE.replace(b"D_Schottky", b"LED"),
            BRIDGE.replace(b"D_Schottky", b"D_Zener"),
        ):
            with self.subTest(xml=invalid), self.assertRaisesRegex(ValueError, "D1"):
                read_kicad(invalid)

    def test_decorated_pin_names_require_matching_library_metadata(self):
        lib = (b'<libparts><libpart lib="Fixture" part="D_Schottky"><pins>'
               b'<pin num="1" name="K" type="passive"/><pin num="2" name="A" type="passive"/>'
               b'</pins></libpart></libparts>')
        xml = BRIDGE.replace(b'libsource part="D_Schottky"', b'libsource lib="Fixture" part="D_Schottky"')
        xml = xml.replace(b'<nets>', lib + b'<nets>').replace(b'pinfunction="K"', b'pinfunction="K_1"')
        xml = xml.replace(b'pinfunction="A"', b'pinfunction="A_2"')
        self.assertEqual(read_kicad(xml), read_kicad(BRIDGE))
        for broken in (
            xml.replace(lib, b''),
            xml.replace(lib, lib + lib),
            xml.replace(b'libpart lib="Fixture"', b'libpart lib="Other"'),
            xml.replace(b'pinfunction="K_1"', b'pinfunction="A_1"'),
            xml.replace(b'pinfunction="K_1"', b'pinfunction="K_2"'),
            xml.replace(b'name="K" type="passive"', b'name="A" type="passive"'),
        ):
            with self.subTest(xml=broken), self.assertRaisesRegex(ValueError, "D1 requires KiCad pin"):
                read_kicad(broken)

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_opamp_net_contact_roles_are_not_inferred_from_the_pin_number(self):
        xml = export_xml((KICAD / "sallen_key.kicad_sch").read_bytes())
        xml = xml.replace(b'pinfunction="-"', b'pinfunction="-_2"')
        xml = xml.replace(b'pinfunction="+"', b'pinfunction="+_3"')
        self.assertIn(b'pinfunction="-_2"', xml)
        self.assertIn(b'pinfunction="+_3"', xml)
        read_kicad(xml)
        for broken in (
            xml.replace(b'pinfunction="-_2"', b'pinfunction="+_2"'),
            xml.replace(b'pinfunction="-_2"', b'pinfunction="-_3"'),
        ):
            self.assertNotEqual(broken, xml)
            with self.subTest(xml=broken), self.assertRaisesRegex(ValueError, r"ideal amplifier pin: O1\.2"):
                read_kicad(broken)
        wrong_declaration = xml.replace(b'name="-" type="input"', b'name="+" type="input"')
        self.assertNotEqual(wrong_declaration, xml)
        with self.assertRaisesRegex(ValueError, "three-pin ideal amplifier"):
            read_kicad(wrong_declaration)

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_native_antiparallel_clipper(self):
        result = convert(KICAD / "diode_clipper.kicad_sch", self.work / "clipper",
                         ROOT / "examples/diode_clipper.cir")
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["reference"]["status"], "matched")
        self.assertEqual(result["measurement"]["dc_points"], 201)
        self.assertEqual(result["measurement"]["audio_samples"], 480)

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_native_input_capacitor_and_schottky_transients(self):
        source = KICAD / "diode_ac_coupled.kicad_sch"
        reference = ROOT / "examples/diode_ac_coupled.cir"
        result = convert(source, self.work / "coupled", reference)
        self.assertEqual(result["reference"]["status"], "matched")
        self.assertEqual(result["analysis"], "tran")
        self.assertEqual(result["status"], "passed")
        parts = {part["id"]: part for part in result["graph"]["components"]}
        self.assertEqual(parts["c1"]["origin"]["pin_nets"], {"1": "IN", "2": "/AC"})
        self.assertEqual(parts["d1"]["origin"]["pin_nets"], {"1": "/GND", "2": "/OUT"})

        changed = self.work / "wrong-value.kicad_sch"
        changed.write_bytes(source.read_bytes().replace(b'"220n"', b'"22n"'))
        with self.assertRaisesRegex(ValueError, "C1 value"):
            convert(changed, self.work / "wrong", reference)
        self.assertFalse((self.work / "wrong").exists())

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_native_schematics_match_pdf_or_reject_faults(self):
        for name in ("rc", "rc_rotated_fields", "high_pass", "high_pass_short", "series_rlc", "sallen_key"):
            with self.subTest(name=name):
                source = KICAD / f"{name}.kicad_sch"
                native = convert(source, self.work / name)
                pdf = convert(source.with_suffix(".pdf"), self.work / (name + "-pdf"), source)
                self.assertEqual(native["status"], "passed")
                self.assertEqual(pdf["status"], "passed")
                self.assertEqual(pdf["reference"]["status"], "matched")
        for name in ("series_rlc_joined", "sallen_key_swapped"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                convert(KICAD / f"{name}.kicad_sch", self.work / name)
            self.assertFalse((self.work / name).exists())
