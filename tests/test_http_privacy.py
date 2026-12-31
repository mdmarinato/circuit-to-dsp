"""Check privacy headers against the local application, including error responses."""

from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import unittest

from app import ConverterHandler


class HttpPrivacyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def request(self, method, path, status, data=None):
        connection = HTTPConnection(*self.address, timeout=10)
        self.addCleanup(connection.close)
        connection.request(method, path, data, {"Content-Type": "text/plain"})
        response = connection.getresponse()
        response.read()
        self.assertEqual(response.status, status)
        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.getheader("Referrer-Policy"), "no-referrer")
        return response.headers

    def test_public_assets(self):
        for path in ("/", "/circuit2vult/", "/studio.css?v=070", "/source-completeness.js?v=0.10.1", "/circuit2vult/source-completeness.js?v=0.10.1"):
            with self.subTest(path=path):
                headers = self.request("GET", path, 200)
                self.assertNotEqual(headers.get("Cache-Control"), "no-store")

    def test_conversion_and_failed_uploads_are_not_cached(self):
        circuit = (Path(__file__).resolve().parents[1] / "examples/loaded_rc.cir").read_bytes()
        for path, data, status in (
            ("/convert", circuit, 200),
            ("/circuit2vult/netlist", circuit, 200),
            ("/convert", b"", 413),
            ("/missing", b"", 404),
        ):
            with self.subTest(path=path, status=status):
                headers = self.request("POST", path, status, data)
                self.assertEqual(headers.get("Cache-Control"), "no-store")
