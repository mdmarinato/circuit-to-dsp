"""Report uploaded native KiCad connectivity separately from DSP support."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from test_kicad_import import RC


class HttpKiCadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.address = server.server_address
        cls.addClassCleanup(server.server_close)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def upload(self, xml, status):
        connection = HTTPConnection(*self.address, timeout=10)
        self.addCleanup(connection.close)
        connection.request("POST", "/circuit2vult/circuit-graph", xml,
                           {"Content-Type": "application/vnd.kicad.netlist+xml"})
        response = connection.getresponse()
        data = response.read()
        self.assertEqual(response.status, status, data)
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        return data

    def test_supported_upload_reports_same_bytes_and_loadable_graph(self):
        with patch("app.subprocess.run", side_effect=AssertionError("Do not invoke KiCad or helpers")):
            result = json.loads(self.upload(RC, 200))
        self.assertEqual(result["native_topology"], {
            "components": 2, "nets": 3, "pin_contacts": 4, "source_sha256": sha256(RC).hexdigest(),
        })
        self.assertIn("r1 in out 10k", result["netlist"])
        self.assertEqual(result["graph"]["components"][0]["origin"]["pin_nets"],
                         {"1": "/OUT", "2": "/GND"})

    def test_native_annotated_drive_matches_spice_export(self):
        from circuit2vult.drive_upload import drive_artifacts
        root = Path(__file__).resolve().parents[1]/"fixtures"
        xml = (root/"kicad/diode_drive.xml").read_bytes()
        spice = drive_artifacts((root/"factory/antiparallel-drive.cir").read_bytes())
        with patch("app.subprocess.run", side_effect=AssertionError("Do not execute uploaded exports")):
            result = json.loads(self.upload(xml, 200))
        self.assertEqual(result["source_sha256"], sha256(xml).hexdigest())
        self.assertEqual(result["translated_netlist_sha256"], sha256(result["translated_netlist"].encode()).hexdigest())
        self.assertEqual(result["native_pin_nets"]["D1"], {"1": "/GND", "2": "/OUT"})
        self.assertEqual(result["native_pin_nets"]["D2"], {"1": "/OUT", "2": "/GND"})
        self.assertEqual(result["native_topology"]["pin_contacts"], 6)
        for key in ("c_sha256", "wav_sha256", "dry_wav_sha256"):
            self.assertEqual(result[key], spice[key])
        for bad in (
                xml.replace(b">1.8</field>", b">1.5</field>", 1),
                xml.replace(b"<fields>", b'<fields><field name="Sim.Library">other.lib</field>', 1),
                xml.replace(b'pinfunction="A_2"', b'pinfunction="K_2"', 1),
        ):
            refused = json.loads(self.upload(bad, 200))
            self.assertIn("previous circuit remains active",refused["message"])
            self.assertNotIn("wav",refused)
            self.assertNotIn("translated_netlist",refused)

    def test_read_only_report_for_valid_unsupported_topology(self):
        xml = RC.replace(b"C1", b"J1").replace(b'part="C"', b'part="Conn_01x02"')
        result = json.loads(self.upload(xml, 200))
        self.assertEqual(result["native_topology"]["pin_contacts"], 4)
        self.assertEqual(result["native_topology"]["source_sha256"], sha256(xml).hexdigest())
        self.assertIn("previous circuit remains active", result["message"])
        for key in ("netlist", "graph", "source", "kernel"):
            self.assertNotIn(key, result)

    def test_reject_bad_structure_and_forbidden_declarations(self):
        for xml in (
            RC.replace(b"</design>", b'<sheet number="2"/></design>'),
            RC.replace(b"<export>", b"<not-kicad>"),
            RC.replace(b'ref="C1"', b'ref="MISSING"', 1),
            RC.replace(b'<node ref="R1" pin="2" pintype="passive"/>',
                       b'<node ref="R1" pin="1" pintype="passive"/>'),
            RC.replace(b'<comp ref="R1">', b'<comp ref="C1">'),
            RC.replace(b'name="/OUT"', b'name="/IN"'),
            b'<!DOCTYPE export>' + RC,
            b'<!ENTITY name "value">' + RC,
            RC[:-4],
        ):
            with self.subTest(xml=xml):
                self.assertNotIn(b"native_topology", self.upload(xml, 422))
