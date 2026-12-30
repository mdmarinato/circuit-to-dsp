"""Do not silently fold non-ASCII component identities or numeric tokens."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import subprocess
import sys
from pathlib import Path
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.circuit_graph import parse_netlist, to_netlist
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
DECK = "R1 in out 1k\nC1 out 0 10n"
COLLISION = "R1 in K 1k\nR2 K out 1k\nR3 k 0 1k\nR4 out 0 1k"


class IdentifierBoundaryTests(unittest.TestCase):
    def test_ngspice_keeps_kelvin_symbol_node_distinct_from_ascii_k(self):
        variants = {"distinct": COLLISION, "merged": COLLISION.replace("K", "k"),
                    "ascii_case": COLLISION.replace("K", "K")}
        measured = {k: abs(v[0]) for k, v in ac_responses(
            {name: ".netlist\n" + text + "\n.end" for name, text in variants.items()}, [1000.]
        ).items()}
        self.assertAlmostEqual(measured["distinct"], 1/3, places=12)
        self.assertAlmostEqual(measured["merged"], 1/5, places=12)
        self.assertEqual(measured["merged"], measured["ascii_case"])

    def test_non_ascii_raw_value_token_is_not_a_spice_literal(self):
        for token in ("1k", "١k", "１k"):
            request = {"deck": "Authored RC\nVIN in 0 AC 1\n" + DECK.replace("1k", token) + "\n.end\n",
                       "frequencies": [1000.], "vectors": ["v(out)"]}
            proc = subprocess.run([sys.executable, "-m", "scripts.spice_ac_worker"],
                                  cwd=ROOT, input=json.dumps(request), text=True,
                                  capture_output=True, timeout=10)
            with self.subTest(token=token):
                if token == "1k":
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                else:
                    self.assertNotEqual(proc.returncode, 0)

    def test_refuse_non_ascii_identities_and_values_with_original_line(self):
        for text, diagnostic in (
            (COLLISION, "ASCII.*node"),
            (DECK.replace("R1", "RK"), "ASCII.*component"),
            ("D1 out 0 modelK", "ASCII.*model"),
            (DECK.replace("1k", "١k"), "ASCII.*value"),
            (DECK.replace("1k", "１k"), "ASCII.*value"),
            (DECK.replace("1k", "1K"), "ASCII.*value"),
        ):
            for markdown, prefix, suffix in ((False, "", ""), (True, "```spice\n", "\n```")):
                with self.subTest(text=text, markdown=markdown), self.assertRaisesRegex(
                    ValueError, diagnostic + rf".*line {1 + int(markdown)}\b"
                ):
                    analyze_netlist((prefix + text + suffix).encode(), markdown=markdown)
        merged = COLLISION.replace("K", "k")
        self.assertEqual(to_netlist(parse_netlist(COLLISION.replace("K", "K"))),
                         to_netlist(parse_netlist(merged)))
        for a, b in (("1kΩ", "1k"), ("2MΩ", "2meg"), ("47nF", "47n"),
                     ("0.01µF", "0.01u"), ("0.01μF", "0.01u")):
            left = f"R1 in out {a}\nC1 out 0 10n" if a.endswith("Ω") else f"R1 in out 1k\nC1 out 0 {a}"
            right = f"R1 in out {b}\nC1 out 0 10n" if a.endswith("Ω") else f"R1 in out 1k\nC1 out 0 {b}"
            self.assertEqual(to_netlist(parse_netlist(left)), to_netlist(parse_netlist(right)))

    def test_all_projection_routes_refuse_connectivity_collision(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    with self.subTest(mount=mount, route=route), closing(
                        HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    ) as conn:
                        conn.request("POST", mount + route, COLLISION.encode(), {"Content-Type": "text/plain"})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"ASCII", body)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
