"""Subcircuit definitions are not top-level passive components."""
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
FORMS = (
    (".subckt unused in out", ".ends unused"),
    (".subckt,unused in out", ".ends,unused"),
    ('.subckt"unused in out', '.ends"unused'),
    (".subckt(unused in out)", ".ends)"),
    (".subckt, unused in out", ".ends, unused"),
)


def hierarchy(opening, closing):
    return BASE + "\n" + opening + "\nR2 out 0 1k\n" + closing


class HierarchyRecordTests(unittest.TestCase):
    def test_actual_ngspice_leaves_unused_subcircuit_uninstantiated(self):
        decks = {str(k): ".netlist\n" + hierarchy(*pair) + "\n.end"
                 for k, pair in enumerate(FORMS)}
        decks["wrong-flat"] = ".netlist\n" + BASE + "\nR2 out 0 1k\n.end"
        results = ac_responses(decks, [1000.])
        expected = 1 / complex(1, 2 * math.pi * .01)
        for k in range(len(FORMS)):
            with self.subTest(form=FORMS[k]):
                self.assertAlmostEqual(abs(results[str(k)][0] - expected), 0., places=10)
        self.assertLess(abs(results["wrong-flat"][0]), abs(expected) * .51)

    def test_all_hierarchy_record_boundaries_keep_original_line(self):
        for pair in FORMS:
            for start, end, md, line in (
                    ("", "", False, 3), (".netlist\n", "\n.end", False, 4),
                    ("# Circuit\n```spice\n", "\n```", True, 5)):
                with self.subTest(pair=pair, line=line), self.assertRaisesRegex(
                        ValueError, rf"SPICE hierarchy \(\.subckt\) on line {line}\b"):
                    analyze_netlist((start + hierarchy(*pair) + end).encode(), markdown=md)
            with self.subTest(closing=pair[1]), self.assertRaisesRegex(
                    ValueError, r"SPICE hierarchy \(\.ends\) on line 3\b"):
                analyze_netlist((BASE + "\n" + pair[1]).encode())

    def test_no_decorated_hierarchy_lost_outside_markdown(self):
        for pair in FORMS:
            for card in pair:
                with self.subTest(card=card), self.assertRaisesRegex(
                        ValueError, r"outside the netlist block on line 5\b"):
                    analyze_netlist(("```spice\n" + BASE + "\n```\n" + card).encode(), markdown=True)
        source = analyze_netlist(BASE.encode())["source"]
        self.assertEqual(analyze_netlist((BASE + "\n* .subckt,unused in out\n* .ends,unused").encode())["source"],
                         source)

    def test_real_http_routes_refuse_before_projection(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    with self.subTest(mount=mount, route=route), closing(
                            HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as conn:
                        conn.request("POST", mount + route, hierarchy(*FORMS[1]).encode(),
                                     {"Content-Type": "text/plain"})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"SPICE hierarchy (.subckt) on line 3", body)
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
