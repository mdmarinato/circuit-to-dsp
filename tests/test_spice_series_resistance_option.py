"""An implicit inductor series resistor must not disappear in flat projection."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import math
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import ac_responses


BASE = "L1 in out 10m\nR1 out 0 1k"


class SeriesResistanceOptionTests(unittest.TestCase):
    def test_actual_spice_implicit_series_resistance_changes_ac_response(self):
        options = {
            "plain": "",
            "assigned": ".options rseries=1k",
            "parenthesized": ".options (rseries=1k)",
            "attached": ".options,rseries=1k",
            "longer": ".options notrseries=1k",
            "bare": ".options rseries",
            "suffix": ".options rseriesfoo=1k",
            "continued": ".options reltol=1e-6\n+ rseries=1k",
            "comment": ".options reltol=1e-6 ; rseries=1k",
        }
        decks = {name: ".netlist\n" + BASE + ("\n" + option if option else "") + "\n.end"
                 for name, option in options.items()}
        decks["explicit"] = ".netlist\nL1 in mid 10m\nRseries mid out 1k\nR1 out 0 1k\n.end"
        measured = {name: abs(values[0]) for name, values in ac_responses(decks, [1000.]).items()}
        for name, value in measured.items():
            with self.subTest(name=name):
                series = 0 if name in {"plain", "comment"} else 1e-3 if name in {"bare", "suffix"} else 1e3
                expected = 1000 / math.hypot(1000 + series, 2 * math.pi * 1000 * .01)
                self.assertAlmostEqual(value, expected, places=10)
        self.assertLess(measured["assigned"], measured["plain"] * .51)
        self.assertAlmostEqual(measured["assigned"], measured["explicit"], places=12)

    def test_refusal_variants_and_preserved_controls(self):
        for row, line in (
            (".options rseries=1k", 3),
            (".options rseries", 3),
            (".options RSeries = 0", 3),
            (".options (rseries=1k)", 3),
            (".options,rseries=1k", 3),
            (".optionsrseries=1k", 3),
            (".opt notrseries=1k", 3),
            (".options rseriesfoo=1k", 3),
            (".opt reltol=1e-6\n* note\n+ rseries=1k", 5),
        ):
            for markdown, prefix, suffix in ((False, "", ""), (True, "```spice\n", "\n```")):
                data = (prefix + BASE + "\n" + row + suffix).encode()
                with self.subTest(row=row, markdown=markdown), self.assertRaisesRegex(
                    ValueError, rf"series resistance option \(rseries\) on line {line + int(markdown)}\b"
                ):
                    analyze_netlist(data, markdown=markdown)
        reference = analyze_netlist(BASE.encode())["source"]
        for row in ("* .options rseries=1k", ".opt reltol=1e-6 ; rseries=1k",
                    ".opt reltol=1e-6 // rseries=1k", ".opt reltol=1e-6 $ rseries=1k",
                    ".opt reltol=1e-6"):
            self.assertEqual(analyze_netlist((BASE + "\n" + row).encode())["source"], reference)

    def test_all_projection_routes_refuse(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    with self.subTest(mount=mount, route=route), closing(
                        HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    ) as conn:
                        conn.request("POST", mount + route, (BASE + "\n.options rseries=1k").encode(),
                                     {"Content-Type": "text/plain"})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"series resistance", body)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
