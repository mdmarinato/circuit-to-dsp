"""Reject raw native CAD before image/PDF parsing without rejecting real PDFs."""
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from app import ConverterHandler
from test_kicad_import import RC
from test_kicad_hierarchy import XML as HIERARCHY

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

    def post(self, route, payload, content_type, **headers):
        connection = HTTPConnection(*self.address, timeout=15)
        try:
            connection.request("POST", route, payload, {"Content-Type": content_type, "X-PDF-Intake": "1", **headers})
            response = connection.getresponse()
            raw = response.read()
            body = (json.loads(raw) if response.getheader("Content-Type").startswith("application/json")
                    else raw.decode("utf-8"))
            return response.status, body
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

    def test_diagnose_exact_legacy_kicad_bytes_before_generic_mime(self):
        header = b"EESchema Schematic File Version 4"
        legacy = b"\xef\xbb\xbf" + header + b"\r\nEELAYER 30 0\r\n"
        for mount in ("", "/circuit2vult"):
            for route in ("/circuit-graph", "/convert", "/analyze", "/netlist"):
                for content_type in ("application/octet-stream", "text/plain", "application/pdf"):
                    with self.subTest(mount=mount, route=route, mime=content_type):
                        status, body = self.post(mount + route, legacy, content_type)
                        self.assertEqual(status, 415)
                        self.assertEqual(set(body), {"message"})
                        self.assertIn("legacy KiCad schematic", body["message"])
                        self.assertIn("request a current XML netlist", body["message"])
        near_miss = header + b" draft\n"
        status, body = self.post("/circuit-graph", near_miss, "application/octet-stream")
        self.assertEqual(status, 415)
        self.assertNotIn("legacy KiCad", body["message"])
        control = b".netlist\nR1 in out 10k\nC1 out 0 100n\n.end\n"
        status, body = self.post("/circuit-graph", control, "text/plain")
        self.assertEqual(status, 200)
        self.assertIn("netlist", body)

    def test_valid_empty_export_has_recovery_not_model_or_pdf_error(self):
        empty = (b'<export><design><sheet number="1"/></design><components/>'
                 b'<libparts/><nets/></export>')
        for mount in ("", "/circuit2vult"):
            status, body = self.post(mount + "/circuit-graph", empty, "application/vnd.kicad.netlist+xml")
            self.assertEqual(status, 422)
            self.assertIn("export is empty: no components or nets", body)
            self.assertIn("request a current XML netlist", body)
            malformed = empty.replace(b"<nets/>", b"")
            status, body = self.post(mount + "/circuit-graph", malformed, "application/vnd.kicad.netlist+xml")
            self.assertEqual(status, 422)
            self.assertIn("Expected a single-sheet KiCad XML netlist.", body)
            self.assertNotIn("export is empty", body)

    def test_kicad_xml_stays_recognized_but_requires_its_native_route(self):
        content_type = "application/vnd.kicad.netlist+xml"
        for mount in ("", "/circuit2vult"):
            status, body = self.post(mount + "/circuit-graph", RC, content_type)
            self.assertEqual(status, 200)
            self.assertIn("native_topology", body)
            for route in ("/convert", "/analyze", "/netlist"):
                with self.subTest(mount=mount, route=route), \
                        patch("app.tempfile.TemporaryDirectory", side_effect=AssertionError("no PDF fallback")):
                    status, body = self.post(mount + route, RC, content_type)
                    self.assertEqual(status, 422)
                    self.assertIn("KiCad XML netlist in Studio (/circuit-graph)", body)

    def test_empty_hierarchy_reports_both_blockers_without_flattening(self):
        empty = (b'<export><design><sheet number="1"/><sheet number="2"/></design>'
                 b'<components/><libparts/><nets/></export>')
        mime = "application/vnd.kicad.netlist+xml"
        for mount in ("", "/circuit2vult"):
            status, body = self.post(mount + "/circuit-graph", empty, mime)
            self.assertEqual(status, 422)
            self.assertIn("lists 2 sheets but contains no components or nets", body)
            self.assertIn("Multi-sheet conversion is not supported", body)
            populated = RC.replace(b"</design>", b'<sheet number="2"/></design>')
            status, body = self.post(mount + "/circuit-graph", populated, mime)
            self.assertEqual(status, 422)
            self.assertIn("Expected a single-sheet KiCad XML netlist.", body)
            self.assertNotIn("contains no components or nets", body)

    def test_populated_hierarchy_is_inspection_only_on_both_mounts(self):
        mime = "application/vnd.kicad.netlist+xml"
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount), patch(
                "app.kicad_compressor_artifacts", side_effect=AssertionError("no model projection")
            ):
                status, body = self.post(mount + "/circuit-graph", HIERARCHY, mime)
                self.assertEqual(status, 200)
                self.assertEqual(set(body), {"native_topology", "message"})
                self.assertEqual(body["native_topology"]["sheets"], 3)
                self.assertEqual(body["native_topology"]["pin_contacts"], 4)
                self.assertIn("previous circuit remains active", body["message"])
                for route in ("/convert", "/analyze", "/netlist"):
                    status, _ = self.post(mount + route, HIERARCHY, mime)
                    self.assertEqual(status, 422)
                for header in ("X-KiCad-Ports", "X-KiCad-Attenuator"):
                    status, body = self.post(mount + "/circuit-graph", HIERARCHY, mime, **{header: ""})
                    self.assertEqual(status, 422)
                    self.assertIn("not model selection", body)
                bad = HIERARCHY.replace(b'<node ref="R2" pin="1"/>', b'<node ref="R9" pin="1"/>')
                status, body = self.post(mount + "/circuit-graph", bad, mime)
                self.assertEqual(status, 422)
                self.assertNotIn("native_topology", body)

    def test_feedback_graph_does_not_open_undamped_or_unstable_circuits(self):
        root = VECTOR_PDF.parents[1]
        good = (root / "fixtures/factory/sallen-key-gain.cir").read_bytes()
        unity = (root / "examples/sallen_key.cir").read_bytes()
        for mount in ("", "/circuit2vult"):
            for value in (b"20k", b"22k"):
                with self.subTest(mount=mount, value=value):
                    bad = good.replace(b"Rf out minus 6k", b"Rf out minus " + value)
                    status, body = self.post(mount + "/circuit-graph", bad, "text/plain")
                    self.assertEqual(status, 200)
                    self.assertIn("graph", body)
                    self.assertIn("undamped or redundant state", body["message"])
                    self.assertIn("The previous circuit remains active.", body["message"])
                    status, rejected = self.post(mount + "/convert", bad, "text/plain")
                    self.assertEqual(status, 422)
                    self.assertIn("undamped or redundant state", rejected)
            for source in (good, unity):
                status, body = self.post(mount + "/circuit-graph", source, "text/plain")
                self.assertEqual(status, 200)
                self.assertIn("netlist", body)
                self.assertNotIn("message", body)

    def test_explicit_initial_state_is_not_silently_discarded(self):
        clean = b"R1 in out 10k\nC1 out 0 100n\n"
        state = clean + b" \t.Ic V(out)=5\n"
        for mount in ("", "/circuit2vult"):
            for route in ("/circuit-graph", "/convert", "/analyze", "/netlist", "/wdf"):
                with self.subTest(mount=mount, route=route):
                    status, body = self.post(mount + route, state, "text/plain")
                    self.assertEqual(status, 422)
                    self.assertIn("SPICE initial conditions (.ic) on line 3", body)
            markdown = b"# Example\n\n```spice\n" + state + b"```\n"
            status, body = self.post(mount + "/circuit-graph", markdown, "text/markdown")
            self.assertEqual(status, 422)
            self.assertIn("on line 6", body)
            status, body = self.post(mount + "/circuit-graph", clean + b"* .ic V(out)=5\n", "text/plain")
            self.assertEqual(status, 200)
            self.assertIn("netlist", body)

    def test_real_pdf_survives_generic_mime_and_normal_pdf_type(self):
        for content_type in ("application/octet-stream", "application/pdf"):
            with self.subTest(content_type=content_type):
                status, body = self.post("/circuit-graph", VECTOR_PDF.read_bytes(), content_type)
                self.assertEqual(status, 200)
                self.assertTrue(body["netlist"])
                self.assertEqual(body["pages"][0]["kind"], "vector")
