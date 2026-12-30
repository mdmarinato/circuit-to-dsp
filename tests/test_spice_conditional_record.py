"""Decorated conditional topology records must not become ordinary passives."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import math
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import ac_responses


BASE = "R1 in out 1k\nC1 out 0 10n"
CASES = {
    "canonical": (".if (0)\nR2 out 0 1k\n.endif", None),
    "comma": (".if,(0)\nR2 out 0 1k\n.endif,", None),
    "quote": ('.if"(0)\nR2 out 0 1k\n.endif"', None),
    "semicolon": (".if,(0)\nR2 out 0 1k\n.endif; end", None),
    "else": (".if,(0)\nR2 out 0 1k\n.else,\nR3 out 0 2k\n.endif,", 2000.),
    "elseif": (".if,(0)\nR2 out 0 1k\n.elseif,(1)\nR3 out 0 2k\n.endif,", None),
}


class ConditionalRecordTests(unittest.TestCase):
    def test_ngspice_actual_conditional_topology_changes_transfer(self):
        deck = lambda s: ".netlist\n" + BASE + "\n" + s + "\n.end"
        variants = {k: deck(row) for k, (row, _) in CASES.items()}
        variants["wrong-flat"] = deck("R2 out 0 1k")
        variants["wrong-flat-else"] = deck("R2 out 0 1k\nR3 out 0 2k")
        results = ac_responses(variants, [1000.])
        for k, (_, load) in CASES.items():
            expected = 1 / complex(1 + (1000. / load if load else 0), 2 * math.pi * .01)
            with self.subTest(case=k):
                self.assertAlmostEqual(abs(results[k][0] - expected), 0., places=10)
        self.assertLess(abs(results["wrong-flat"][0]), abs(results["comma"][0]) * .51)
        self.assertLess(abs(results["wrong-flat-else"][0]), abs(results["else"][0]) * .61)

    def test_original_line_and_all_decorated_directives(self):
        for name, (row, _) in CASES.items():
            for start, end, md, line in (
                    ("", "", False, 3), (".netlist\n", "\n.end", False, 4),
                    ("# Circuit\n```spice\n", "\n```", True, 5)):
                data = (start + BASE + "\n" + row + end).encode()
                with self.subTest(case=name, line=line), self.assertRaisesRegex(
                        ValueError, rf"conditional topology \(\.if\) on line {line}\b"):
                    analyze_netlist(data, markdown=md)
        for card, name in ((".elseif,(1)", "elseif"), (".else,", "else"),
                           (".endif;", "endif"), ('.endif"', "endif")):
            with self.subTest(card=card), self.assertRaisesRegex(
                    ValueError, rf"conditional topology \(\.{name}\) on line 3\b"):
                analyze_netlist((BASE + "\n" + card).encode())

    def test_markdown_outside_and_comment_control(self):
        source = analyze_netlist(BASE.encode())["source"]
        for card in ("* .if,(0)", ".options reltol=1e-6 ; .else,"):
            self.assertEqual(analyze_netlist((BASE + "\n" + card).encode())["source"], source)
        for card in (".else,", ".endif;", '.endif"'):
            with self.subTest(card=card), self.assertRaisesRegex(
                    ValueError, r"outside the netlist block on line 5\b"):
                analyze_netlist(("```spice\n" + BASE + "\n```\n" + card).encode(), markdown=True)

    def test_real_http_routes(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    with self.subTest(mount=mount, route=route), closing(
                            HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as conn:
                        conn.request("POST", mount + route, (BASE + "\n" + CASES["comma"][0]).encode(),
                                     {"Content-Type": "text/plain"})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"conditional topology (.if) on line 3", body)
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
