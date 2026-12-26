"""Bounded connectivity diagnostics, using authored graphs only."""

from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from circuit2dsp.circuit_graph import parse_netlist
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.coupled import CoupledSolver

CORE = "R1 in out 1k\nR2 out 0 2k"
DIODE = CORE + "\nD1 out 0 DSI"
OPEN = "\nR3 out socket"
ISLAND = "\nR4 alpha 0 10k\nC1 alpha 0 10n"
CASES = (
    (CORE.replace("out 0", "out ret"), "Missing required terminals: ground (0)"),
    (CORE + OPEN + " 1k", "Open terminals: socket"),
    (CORE + ISLAND, "No path from IN without crossing ground: alpha"),
    ("R1 in out 1k\nR2 in out 2k" + ISLAND, "No return path from IN to ground (0)"),
    (CORE + ISLAND + OPEN + " 1k", "No path from IN without crossing ground: alpha. Open terminals: socket"),
)


class ConnectedNodeDiagnosticsTest(unittest.TestCase):
    def test_distinguishes_missing_branched_and_ground_isolated_nodes(self):
        for deck, expected in CASES:
            with self.subTest(deck=deck):
                with self.assertRaises(ValueError) as caught:
                    analyze_netlist(deck.encode())
                self.assertIn(expected, str(caught.exception))

    def test_coupled_solver_uses_same_boundary_and_valid_reference(self):
        for deck, expected in CASES:
            cathode = "ret" if " out ret " in deck else "in" if "return path" in expected else "0"
            invalid = deck + f"\nD1 out {cathode} DSI"
            with self.subTest(deck=deck):
                with self.assertRaises(ValueError) as caught:
                    CoupledSolver(parse_netlist(invalid), sample_rate=None)
                self.assertIn(expected, str(caught.exception))
        nominal = CoupledSolver(parse_netlist(DIODE), sample_rate=None)
        actual, _ = nominal.step(.1)
        self.assertAlmostEqual(actual["out"], .066666659, places=7)

    def test_http_keeps_nonlinear_graph_for_review_but_refuses_dsp(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            def post(path, payload):
                with closing(HTTPConnection(*server.server_address, timeout=5)) as connection:
                    connection.request("POST", path, payload, {"Content-Type": "text/plain"})
                    reply = connection.getresponse()
                    return reply.status, reply.getheader("Content-Disposition"), reply.read()

            expected = b"No path from IN without crossing ground: alpha"
            with patch("wave.open", side_effect=AssertionError("Unexpected media")):
                for mount in ("", "/circuit2vult"):
                    with self.subTest(mount=mount):
                        status, _, body = post(mount + "/circuit-graph", (DIODE + ISLAND).encode())
                        self.assertEqual(status, 200, body)
                        review = json.loads(body)
                        self.assertIn("alpha", review["graph"]["nodes"])
                        self.assertIn(expected.decode(), review["message"])
                        self.assertIn("previous circuit remains active", review["message"])
                        status, download, body = post(mount + "/convert", (DIODE + ISLAND).encode())
                        self.assertEqual(status, 422, body)
                        self.assertIsNone(download)
                        self.assertIn(expected, body)
                        status, _, body = post(mount + "/circuit-graph", DIODE.encode())
                        self.assertEqual(status, 200, body)
                        self.assertNotIn("message", json.loads(body))
        finally:
            server.shutdown()
            worker.join()
            server.server_close()
