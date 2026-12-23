"""Report uploaded native KiCad connectivity separately from DSP support."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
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
