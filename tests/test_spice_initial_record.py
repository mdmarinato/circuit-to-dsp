"""Decorated initial-condition cards must not lose capacitor state."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
import unittest

import numpy as np

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import diode_probes


BASE = "R1 in out 1k\nC1 out 0 1u"
ACTIVE = (".ic v(out)=1", ".ic(v(out)=1)", ".ic,v(out)=1",
          ".IC)v(out)=1", '.ic"v(out)=1')


class InitialConditionRecordTests(unittest.TestCase):
    def test_actual_ngspice_decorated_cards_preserve_initial_voltage(self):
        samples = np.zeros(8)
        rate = 48000
        expected = np.exp(-np.arange(len(samples)) / (rate * .001))
        for card in ("", *ACTIVE, "* .ic(v(out)=1)", ".nodeset(v(out)=1)"):
            with self.subTest(card=card):
                _, _, audio = diode_probes(
                    ".netlist\n" + BASE + "\n" + card + "\n.end",
                    samples, rate, ("out",), sweep=False)
                wanted = expected if card in ACTIVE else samples
                np.testing.assert_allclose(audio["out"], wanted, atol=2e-6, rtol=0)

    def test_decorated_cards_are_refused_with_original_line(self):
        for card in ACTIVE:
            for beginning,ending,markdown,line in (
                ("", "", False, 3),
                (".netlist\n", "\n.end", False, 4),
                ("# Circuit\n```spice\n", "\n```", True, 5),
            ):
                data = (beginning + BASE + "\n" + card + ending).encode()
                with self.subTest(card=card, markdown=markdown), self.assertRaisesRegex(
                        ValueError, rf"initial conditions \(\.ic\) on line {line}\b"):
                    analyze_netlist(data, markdown=markdown)

    def test_decorated_card_outside_selected_markdown_is_not_dropped(self):
        for card in ACTIVE:
            for data, line in (
                    (card + "\n```spice\n" + BASE + "\n```", 1),
                    ("```spice\n" + BASE + "\n```\n" + card, 5)):
                with self.subTest(card=card, line=line), self.assertRaisesRegex(
                        ValueError, rf"outside the netlist block on line {line}\b"):
                    analyze_netlist(data.encode(), markdown=True)

    def test_comments_and_noninitial_directives_keep_original_source(self):
        source = analyze_netlist(BASE.encode())["source"]
        for card in ("* .ic(v(out)=1)", ".nodeset(v(out)=1)",
                     ".options reltol=1e-6 ; .ic(v(out)=1)"):
            with self.subTest(card=card):
                self.assertEqual(analyze_netlist((BASE + "\n" + card).encode())["source"], source)

    def test_all_projection_routes_refuse_before_export(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    with self.subTest(mount=mount, route=route), closing(
                            HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as conn:
                        conn.request("POST", mount + route, (BASE + "\n.ic,v(out)=1").encode(),
                                     {"Content-Type": "text/plain"})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"initial conditions (.ic) on line 3", body)
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
