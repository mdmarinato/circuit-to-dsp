"""Exercise the read-only profile without calling any media path."""
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from test_circuitjs import compress_drawing

DRAWING = b"""$ 1 1e-5 0.8 60 10 50
a 0 16 80 16 0 12 -12 1000000 -1 -6
r 0 0 80 0 0 8200
w 80 0 80 16 0
r 80 32 0 32 0 68000
w 80 16 80 32 0
r 0 32 -80 32 0 68000
g -80 32 -80 64 0
c 0 0 -80 0 0 330e-9 -1
g -80 0 -80 -32 0
211 80 16 160 16 0 1 8000 1
o 7 8 0 2083 10 0.0125 0 -1 0
o 9 16 0 2090 20 0.00009765625 1 -1 0
"""

MUTATIONS = (
    (b"80 0 80 16", b"80 0 80 -16"),      # timing loop disconnected
    (b"12 -12", b"12 0"),                  # not bipolar
    (b"330e-9 -1", b"330e-9 NaN"),
    (b"o 7 8", b"o 6 8"),                  # wrong scope attachment
    (b"1000000 -1 -6", b"1000000 -2 -6"),  # saved capacitor disagrees with the saved input
    (b"c 0 0 -80 0 0", b"c -80 0 0 0 0"), # reverse the stored-voltage convention
    (b"211 80 16", b"211 0 0"),           # probe must attach to the output net
)


class BipolarInspectionTest(unittest.TestCase):
    def test_routes_keep_the_original_and_inspect_without_export(self):
        zipped = compress_drawing(DRAWING)
        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def post(route, raw, mime):
                conn = HTTPConnection("127.0.0.1", server.server_port, timeout=6)
                try:
                    conn.request("POST", route, raw, {"Content-Type": "text/plain" if mime == "plain" else f"application/vnd.circuitjs.{mime}"})
                    response = conn.getresponse()
                    body = response.read()
                    return (response.status, json.loads(body) if body.startswith(b"{") else body)
                finally:
                    conn.close()

            try:
                with patch("circuit2vult.circuitjs_oscillator._preview",
                           side_effect=AssertionError("Do not render media")):
                    for mount in ("", "/circuit2vult"):
                        for mode, raw in (("plain", DRAWING), ("text", DRAWING), ("ctz", zipped)):
                            with self.subTest(mount=mount, mode=mode):
                                status, response = post(mount+"/circuit-graph", raw, mode)
                                self.assertEqual(status, 200, response)
                                self.assertEqual(set(response), {"kind", "inspection", "message"})
                                self.assertEqual(response["kind"], "circuitjs_bipolar_inspection")
                                evidence = response["inspection"]
                                self.assertEqual(evidence["source_sha256"], sha256(raw).hexdigest())
                                self.assertEqual(evidence["decoded_sha256"], sha256(DRAWING).hexdigest())
                                self.assertEqual(evidence["saturation_limits_v"], [-12, 12])
                                self.assertEqual(evidence["timing_capacitor"]["saved_voltage_v"], -1)
                                self.assertEqual(evidence["timing_resistor"]["ohms"], 8200)
                                self.assertFalse(evidence["export_ready"])
                                self.assertFalse(evidence["simulation_executed"])
                                for route in ("/convert", "/analyze", "/netlist"):
                                    self.assertEqual(post(mount+route, raw, mode)[0], 422)
                        for before, after in MUTATIONS:
                            mutant = DRAWING.replace(before, after, 1)
                            self.assertNotEqual(mutant, DRAWING)
                            self.assertEqual(post(mount+"/circuit-graph", mutant, "text")[0], 422)
            finally:
                server.shutdown()
                thread.join()
