"""Typed and fallback CircuitJS profiles share the text record boundary."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from circuit2dsp.circuitjs import passive_lines
from circuit2vult.circuitjs_oscillator import decode_circuitjs, inspect_oscillator, studio_circuitjs_import
from test_circuitjs import FILTER, compress_drawing

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/falstad/relaxation-oscillator.ctz"


class CircuitJSRecordBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.text = decode_circuitjs(FIXTURE.read_bytes(), compressed=True)

    def test_oscillator_recognition_cannot_create_records_from_controls(self):
        reference = inspect_oscillator(self.text)
        for sep in ("\r\n", "\r"):
            text = self.text.replace("\n", sep)
            self.assertEqual(inspect_oscillator(text), reference)
            # Decoded text stays exact for provenance hashes.
            self.assertEqual(decode_circuitjs(text.encode(), compressed=False), text)
        for sep in ("\v", "\f", "\x1c", "\x85", "\u2028", "\u2029"):
            text = self.text.replace("\n", sep, 1)
            with self.subTest(separator=repr(sep)), self.assertRaisesRegex(
                ValueError, rf"U\+{ord(sep):04X}.*line 1"
            ):
                inspect_oscillator(text)

    def test_direct_passive_profile_refuses_non_record_separator(self):
        with self.assertRaisesRegex(ValueError, r"U\+000B.*line 1"):
            passive_lines(FILTER.replace("\n", "\v", 1))

    def test_before_any_profile_dispatch_plain_and_compressed(self):
        for profile in (FILTER, self.text):
            for compressed in (False, True):
                mutated = profile.replace("\n", "\v", 1).encode()
                raw = compress_drawing(mutated) if compressed else mutated
                with self.subTest(profile=profile[:20], compressed=compressed), patch(
                    "circuit2vult.circuitjs_oscillator._oscillator_artifacts",
                    return_value={"should_not_dispatch": True}
                ) as emitter:
                    with self.assertRaisesRegex(ValueError, r"U\+000B.*line 1"):
                        studio_circuitjs_import(raw, compressed=compressed)
                    emitter.assert_not_called()

    def test_typed_http_oscillator_fallback_refuses_before_export(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            raw = self.text.replace("\n", "\u2028", 1).encode()
            for mount in ("", "/circuit2vult"):
                for mime, data in (("application/vnd.circuitjs.text", raw),
                                   ("application/vnd.circuitjs.ctz", compress_drawing(raw))):
                    with self.subTest(mount=mount, mime=mime), closing(
                        HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                    ) as conn:
                        conn.request("POST", mount + "/circuit-graph", data, {"Content-Type": mime})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"U+2028", body)
                        self.assertNotIn(b'"vult_source"', body)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
