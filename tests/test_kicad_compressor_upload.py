"""Real KiCad XML import of the declared feed-forward compressor fixture."""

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
from circuit2vult.compressor_upload import compressor_artifacts
from circuit2vult.kicad_leveler import export_pair


ROOT = Path(__file__).resolve().parents[1]
KICAD = ROOT / "fixtures/kicad"
SCHEMATIC = KICAD / "feedforward_compressor.kicad_sch"
REFERENCE = ROOT / "fixtures/factory/feedforward-compressor.cir"


def fresh_export(source):
    with TemporaryDirectory() as tmp:
        return export_pair(source, Path(tmp))


@unittest.skipUnless(shutil.which("kicad-cli"), "KiCad 10 required")
class KiCadCompressorUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xml, cls.spice = fresh_export(SCHEMATIC.read_bytes())
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, data, mount="", **header):
        conn = HTTPConnection(*self.address, timeout=10)
        try:
            conn.request("POST", mount + "/circuit-graph", data,
                         {"Content-Type": "application/vnd.kicad.netlist+xml", **header})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def successful(self, data, mount=""):
        status, raw = self.post(data, mount)
        self.assertEqual(status, 200, raw)
        return json.loads(raw)

    def test_fixture_spice_and_xml_have_exact_reference_wav_and_c(self):
        reference = compressor_artifacts(REFERENCE.read_bytes())
        spice = compressor_artifacts(self.spice)
        for mount in ("", "/circuit2vult"):
            with patch("subprocess.run", side_effect=AssertionError("Do not spawn KiCad or SPICE on upload")):
                result = self.successful(self.xml, mount)
            self.assertEqual(result["kind"], "generated_compressor")
            self.assertEqual(result["source_format"], "kicad_xml")
            self.assertEqual(result["source_evidence_scope"], "exported_xml_only")
            self.assertEqual(result["source_sha256"], sha256(self.xml).hexdigest())
            scope = result["native_topology"]
            self.assertEqual((scope["components"], scope["nets"], scope["pin_contacts"]), (9, 6, 15))
            self.assertEqual(scope["source_sha256"], result["source_sha256"])
            self.assertEqual(result["native_ports"], {
                "in": {"role": "input", "reference": "TP1", "pin": "1"},
                "out": {"role": "output", "reference": "TP2", "pin": "1"},
                "0": {"role": "return", "reference": "TP3", "pin": "1"},
            })
            self.assertEqual(result["native_pin_nets"]["B2"], {"1": "0", "2": "env"})
            self.assertEqual(result["native_pin_nets"]["B3"], {"1": "env", "2": "0"})
            canonical = result["translated_netlist"].encode("ascii")
            self.assertEqual(result["translated_netlist_sha256"], sha256(canonical).hexdigest())
            self.assertNotEqual(result["source_sha256"], result["translated_netlist_sha256"])
            as_cir = compressor_artifacts(canonical)
            for field in ("wav", "dry_wav", "c_source", "c_sha256"):
                self.assertEqual(result[field], reference[field])
                self.assertEqual(result[field], spice[field])
                self.assertEqual(result[field], as_cir[field])

    def test_real_ki_cad_attack_variant_and_stable_reordered_projection(self):
        model = SCHEMATIC.read_bytes()
        changed_model = model.replace(b"/10000", b"/20000", 1)
        self.assertNotEqual(model, changed_model)
        variant_xml, variant_spice = fresh_export(changed_model)
        original, variant = self.successful(self.xml), self.successful(variant_xml)
        self.assertAlmostEqual(original["attack_ms"], 10.)
        self.assertAlmostEqual(variant["attack_ms"], 20.)
        for field in ("c_sha256", "wav_sha256", "translated_netlist_sha256"):
            self.assertNotEqual(original[field], variant[field])
        self.assertEqual(variant["dry_wav_sha256"], original["dry_wav_sha256"])
        self.assertEqual(variant["c_source"], compressor_artifacts(variant_spice)["c_source"])
        root = ET.fromstring(variant_xml)
        for tag in ("components", "nets"):
            entries = root.find(tag)
            entries[:] = entries[::-1]
        reordered = self.successful(ET.tostring(root))
        self.assertNotEqual(reordered["source_sha256"], variant["source_sha256"])
        self.assertEqual(reordered["translated_netlist_sha256"], variant["translated_netlist_sha256"])

    def test_wrong_wiring_and_unbounded_models_never_render(self):
        def swap_charge_pins():
            root = ET.fromstring(self.xml)
            nodes = root.findall("nets/net/node[@ref='B2']")
            self.assertEqual(len(nodes), 2)
            a, b = nodes
            for key in ("pin", "pinfunction"):
                a_value, b_value = a.attrib[key], b.attrib[key]
                a.set(key, b_value)
                b.set(key, a_value)
            return ET.tostring(root)
        bad_sources = (
            swap_charge_pins(),
            self.xml.replace(b"V=abs(v(in))", b"V=abs(v(out))"),
            self.xml.replace(b"1=+ 2=-", b"1=- 2=+"),
            self.xml.replace(b"/10000", b"/90000"),
            self.xml.replace(b")/10000", b")/10000+v(out)"),
            self.xml.replace(b'<value>1u</value>', b'<value>1u</value><value>2u</value>'),
            self.xml.replace(b'name="P" type="passive"', b'name="Extra" type="passive"', 1),
        )
        self.assertTrue(all(bad != self.xml for bad in bad_sources))
        for bad in bad_sources:
            for mount in ("", "/circuit2vult"):
                status, raw = self.post(bad, mount)
                self.assertEqual(status, 422, raw)
                self.assertIn(b"Unsupported KiCad compressor", raw)
                self.assertNotIn(b"c_source", raw)

    def test_digest_bound_manual_ports_cannot_override_declared_roles(self):
        selection = json.dumps({"source_sha256": sha256(self.xml).hexdigest(),
                                "in": "out", "out": "in", "return": "0"})
        status, raw = self.post(self.xml, **{"X-KiCad-Ports": selection})
        self.assertEqual(status, 422, raw)
        self.assertIn(b"do not select alternate ports", raw)

    def test_other_tool_fixtures_keep_their_identity(self):
        passive = self.successful((KICAD / "rc_ladder_pot_divider.xml").read_bytes())
        self.assertIn("native_topology", passive)
        self.assertNotIn("kind", passive)
        leveler_xml, _ = fresh_export((KICAD / "two_reservoir_leveler.kicad_sch").read_bytes())
        leveler = self.successful(leveler_xml)
        self.assertEqual(leveler["kind"], "generated_leveler")
        self.assertEqual(leveler["native_topology"]["pin_contacts"], 17)


if __name__ == "__main__":
    unittest.main()
