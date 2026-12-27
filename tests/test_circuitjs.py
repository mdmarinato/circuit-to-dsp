"""Check the supported subset of passive CircuitJS drawings."""
import json
from pathlib import Path
import subprocess
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler

from circuit2dsp.circuitjs import passive_lines
from circuit2dsp.converter import analyze_netlist
from circuit2vult.circuitjs_oscillator import inspect_oscillator

FILTER = """$ 1 5e-6 10 50 5 50
170 0 0 -10 0 3 10 1000 5 0.1
O 40 0 60 0 0
g 40 20 40 30 0
r 0 0 20 0 0 4.7E3
c 40 0 40 20 0 47e-9 0
w 40 0 30 0 0
w 20 0 30 0 0
"""


def compress_drawing(data):
    return subprocess.run([
        "node", "-e",
        "process.stdout.write(require('lz-string').compressToEncodedURIComponent("
        "require('fs').readFileSync(0, 'utf8')))",
    ], input=data, cwd=Path(__file__).resolve().parents[1],
        capture_output=True, check=True, timeout=5).stdout


class CircuitJSTests(unittest.TestCase):
    def test_wire_union_and_si_values(self):
        rows = passive_lines(FILTER).splitlines()
        self.assertEqual(rows[4:6], ["r1 in out 4700", "c1 out 0 0.000000047"])
        self.assertEqual(analyze_netlist(FILTER.encode())["source"],
                         analyze_netlist(b"R1 in out 4700\nC1 out 0 0.000000047")["source"])

    def test_reject_ambiguous_or_lossy_conversion(self):
        for source in (FILTER + "g 40 20 40 30 0", FILTER + "w 0 0 40 0 0",
                       FILTER + "d 0 0 40 20 0", FILTER.replace("47e-9 0", "47e-9 1"),
                       FILTER.replace("4.7E3", "NaN"), FILTER.replace("4.7E3", "1e100000"),
                       FILTER.replace("w 20 0", "w 21 0")):
            with self.subTest(source=source), self.assertRaises(ValueError):
                passive_lines(source)


    def test_studio_typed_and_compressed_passive_match_plain_text(self):
        compressed = compress_drawing(FILTER.encode())
        compressed_state = compress_drawing(FILTER.replace("47e-9 0", "47e-9 1").encode())
        compressed_spice = compress_drawing(b"R1 in out 4700\nC1 out 0 47n")
        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                def upload(path, raw, content_type):
                    connection = HTTPConnection(*server.server_address, timeout=8)
                    try:
                        connection.request("POST", path, raw, {"Content-Type": content_type})
                        response = connection.getresponse()
                        return response.status, response.read()
                    finally:
                        connection.close()

                typed = "application/vnd.circuitjs.text"
                ctz = "application/vnd.circuitjs.ctz"
                for mount in ("", "/circuit2vult"):
                    with self.subTest(mount=mount):
                        graph = mount + "/circuit-graph"
                        raw = FILTER.encode()
                        status, expected = upload(graph, raw, "text/plain")
                        self.assertEqual(status, 200, expected)
                        observed, body = upload(graph, raw, typed)
                        self.assertEqual(observed, 200, body)
                        result = json.loads(body)
                        self.assertEqual(result, json.loads(expected))
                        self.assertIn("r1 in out 4700", result["netlist"])
                        status, zipped = upload(graph, compressed, ctz)
                        self.assertEqual(status, 200, zipped)
                        self.assertEqual(json.loads(zipped), result)
                        status, compiled = upload(
                            mount + "/convert", result["netlist"].encode(), "text/plain")
                        self.assertEqual(status, 200, compiled)
                        for path, refused, mime in (
                            (graph, raw.replace(b"47e-9 0", b"47e-9 1"), typed),
                            (graph, b"R1 in out 4700\nC1 out 0 47n", typed),
                            (mount + "/convert", raw, typed),
                            (graph, compressed_state, ctz),
                            (graph, compressed_spice, ctz),
                            (graph, compressed + b"AAAA", ctz),
                            (graph, b"https://example.test/circuit?ctz=" + compressed, ctz),
                            (mount + "/convert", compressed, ctz),
                        ):
                            status, body = upload(path, refused, mime)
                            self.assertEqual(status, 422, body)
                            self.assertNotIn(b'"vult"', body)
                            if path == graph and refused in (
                                raw.replace(b"47e-9 0", b"47e-9 1"), compressed_state,
                            ):
                                self.assertIn(b"Passive circuit: Use zero initial conditions", body)
                                self.assertIn(b"Catalog oscillator:", body)
            finally:
                server.shutdown()
                worker.join()


    def test_studio_reports_why_the_passive_profile_rejected_the_drawing(self):
        from circuit2vult.circuitjs_oscillator import studio_circuitjs_import

        saved_state = FILTER.replace("47e-9 0", "47e-9 1").encode()
        open_terminal = FILTER.replace("w 20 0", "w 21 0").encode()
        for source, reason in (
            (saved_state, "Use zero initial conditions"),
            (open_terminal, "open terminal"),
        ):
            for compressed in (False, True):
                with self.subTest(reason=reason, compressed=compressed):
                    raw = compress_drawing(source) if compressed else source
                    with self.assertRaises(ValueError) as error:
                        studio_circuitjs_import(raw, compressed=compressed)
                    message = str(error.exception)
                    self.assertIn("Passive circuit:", message)
                    self.assertIn(reason, message)
                    self.assertIn("Catalog oscillator:", message)

    def test_original_oscillator_keeps_exact_decoded_input_and_dispatch(self):
        fixture = Path(__file__).resolve().parents[1] / "fixtures/falstad/relaxation-oscillator.ctz"
        raw = fixture.read_bytes()
        seen = []

        def qualified_dispatch(original, decoded, *, compressed):
            self.assertEqual(original, raw)
            self.assertTrue(compressed)
            self.assertAlmostEqual(inspect_oscillator(decoded)["frequency_hz"],
                                   40.5867928984, places=8)
            seen.append(decoded)
            return {"kind": "oscillator_dispatch_only"}

        from circuit2vult import circuitjs_oscillator as importer
        with patch.object(importer, "_oscillator_artifacts", side_effect=qualified_dispatch), \
             patch.object(importer, "decode_circuitjs", wraps=importer.decode_circuitjs) as decode:
            self.assertEqual(importer.studio_circuitjs_import(raw, compressed=True),
                             (None, {"kind": "oscillator_dispatch_only"}))
            decode.assert_called_once_with(raw, compressed=True)
        self.assertEqual(len(seen), 1)
