"""Reject raw native CAD before image/PDF parsing without rejecting real PDFs."""
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from app import ConverterHandler

VECTOR_PDF = Path(__file__).resolve().parents[1] / "examples/vector_rc.pdf"


class IntakeFormatsTests(TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.address = server.server_address
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, route, payload, content_type):
        connection = HTTPConnection(*self.address, timeout=15)
        try:
            connection.request("POST", route, payload, {"Content-Type": content_type, "X-PDF-Intake": "1"})
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_opaque_binary_never_reaches_pdf_reader(self):
        sample = b"\x01\x00unsupported design\x00\xff"
        for mount in ("", "/circuit2vult"):
            for route in ("/circuit-graph", "/convert", "/analyze", "/netlist"):
                for content_type in ("application/octet-stream", "application/pdf"):
                    with self.subTest(mount=mount, route=route, content_type=content_type), \
                            patch("app.tempfile.TemporaryDirectory", side_effect=AssertionError("do not parse binary")):
                        status, body = self.post(mount + route, sample, content_type)
                        self.assertEqual(status, 415)
                        self.assertEqual(set(body), {"message"})
                        self.assertIn("export or print it to PDF", body["message"])

    def test_real_pdf_survives_generic_mime_and_normal_pdf_type(self):
        for content_type in ("application/octet-stream", "application/pdf"):
            with self.subTest(content_type=content_type):
                status, body = self.post("/circuit-graph", VECTOR_PDF.read_bytes(), content_type)
                self.assertEqual(status, 200)
                self.assertTrue(body["netlist"])
                self.assertEqual(body["pages"][0]["kind"], "vector")
