"""Actual KiCad leveler XML only: source, model and port evidence stay separate."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from app import ConverterHandler
from circuit2vult.kicad_leveler import export_pair
from circuit2vult.memory_upload import leveler_artifacts


ROOT = Path(__file__).resolve().parents[1]
SCHEMATIC = ROOT / "fixtures/kicad/two_reservoir_leveler.kicad_sch"
FACTORY = ROOT / "fixtures/factory/two-reservoir-leveler.cir"
NATIVE = "application/vnd.kicad.netlist+xml"


@unittest.skipUnless(shutil.which("kicad-cli"), "KiCad 10 required")
class KiCadLevelerUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as tmp:
            cls.xml, cls.spice = export_pair(SCHEMATIC.read_bytes(), Path(tmp))
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, data, mount="", route="/circuit-graph"):
        conn = HTTPConnection(*self.address, timeout=10)
        try:
            conn.request("POST", mount + route, data, {"Content-Type": NATIVE})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_actual_exports_are_exact_audio_and_c_with_separate_provenance(self):
        expected = leveler_artifacts(FACTORY.read_bytes())
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount), patch("subprocess.run", side_effect=AssertionError("No subprocess on upload")):
                status, raw = self.post(self.xml, mount)
                assert status == 200, raw
                result = json.loads(raw)
                self.assertEqual(result["kind"], "generated_leveler")
                self.assertEqual(result["source_evidence_scope"], "exported_xml_only")
                self.assertEqual(result["native_topology"]["pin_contacts"], 17)
                self.assertEqual(result["native_pin_nets"]["B7"], {"1": "out", "2": "0"})
                self.assertEqual(result["native_ports"]["in"], {"role": "input", "reference": "TP1", "pin": "1"})
                canonical = result["translated_netlist"].encode("ascii")
                self.assertEqual(result["source_sha256"], sha256(self.xml).hexdigest())
                self.assertEqual(result["translated_netlist_sha256"], sha256(canonical).hexdigest())
                self.assertNotEqual(result["source_sha256"], result["translated_netlist_sha256"])
                self.assertEqual(leveler_artifacts(canonical)["c_source"], expected["c_source"])
                for field in ("c_source", "c_sha256", "dry_wav", "wav"):
                    self.assertEqual(result[field], expected[field])

    def test_reordered_xml_changes_identity_but_not_model_and_rc_variant_changes_both(self):
        root = ET.fromstring(self.xml)
        for name in ("components", "nets"):
            bucket = root.find(name)
            bucket[:] = bucket[::-1]
        reorder = ET.tostring(root)
        variant = self.xml.replace(b"<value>35k</value>", b"<value>70k</value>", 1)
        base, same, changed = (json.loads(self.post(blob)[1]) for blob in (self.xml, reorder, variant))
        self.assertNotEqual(base["source_sha256"], same["source_sha256"])
        self.assertEqual(base["translated_netlist_sha256"], same["translated_netlist_sha256"])
        self.assertAlmostEqual(changed["fast_ms"], 70.)
        self.assertNotEqual(base["c_sha256"], changed["c_sha256"])

    def test_ordinary_xml_is_not_upgraded(self):
        xml = (ROOT / "fixtures/kicad/rc_ladder_pot_divider.xml").read_bytes()
        status, raw = self.post(xml)
        self.assertEqual(status, 200, raw)
        result = json.loads(raw)
        self.assertIn("native_topology", result)
        self.assertNotIn("kind", result)
        self.assertNotIn("wav", result)

    def test_malformed_profiles_do_not_fall_back_to_audio(self):
        def moved_contact():
            root = ET.fromstring(self.xml)
            old = root.find("nets/net[@name='fast']")
            node = old.find("node[@ref='R2'][@pin='2']")
            old.remove(node)
            root.find("nets/net[@name='slow']").append(node)
            return ET.tostring(root)
        for control in (
            moved_contact(),
            self.xml.replace(b"v=abs(v(in))", b"v=abs(v(out))"),
            self.xml.replace(b"1=+ 2=-", b"1=- 2=+"),
            self.xml.replace(b'name="P" type="passive"', b'name="Alien" type="passive"', 1),
            self.xml.replace(b'<value>35k</value>', b'<value>35k</value><value>99k</value>'),
            self.xml.replace(b'<property name="Sim.Device"', b'<property name="Spice.Model" value="other"/><property name="Sim.Device"', 1),
        ):
            self.assertNotEqual(control, self.xml)
            for mount in ("", "/circuit2vult"):
                status, raw = self.post(control, mount)
                self.assertEqual(status, 422, raw)
                self.assertIn(b"Unsupported KiCad leveler", raw)
                self.assertNotIn(b"c_source", raw)


if __name__ == "__main__":
    unittest.main()
