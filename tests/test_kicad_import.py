"""Check native KiCad pin assignments independently of the vector PDF reader."""

from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from circuit2dsp.converter import ROOT
from circuit2vult.automatic import convert
from circuit2vult.kicad import read_kicad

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
