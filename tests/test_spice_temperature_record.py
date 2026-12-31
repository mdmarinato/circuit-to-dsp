"""Explicit operating temperatures cannot disappear from flat diode decks."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import subprocess
import sys
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist


BASE = "R1 in out 10k\nD1 out 0 DSI"
ACTIVE = (".temp 80", '.temp"80', '.temp"80"', '.TEMP" 80"', ".temp+80")


def measured(card):
    deck = ("Owned diode temperature\nVIN in 0 DC 0 PWL(0 0 0.0001 0)\n"
            + BASE + "\n.model DSI D(IS=1e-12 N=1)\n" + card + "\n.end\n")
    request = {"deck": deck, "stimulus": [0, 0, 0], "sample_rate": 48000.,
               "probes": ["out"], "sweep": True}
    result = subprocess.run([sys.executable, "-m", "scripts.spice_transient_worker"],
                            input=json.dumps(request), text=True, capture_output=True,
                            check=True, timeout=120)
    raw = json.loads(result.stdout)
    index = 170
    if abs(raw["dc_in"][index] - .7) > 1e-9:
        raise ValueError("Wrong DC sweep point.")
    return raw["dc_out"]["out"][index]


class TemperatureRecordTests(unittest.TestCase):
    def test_real_ngspice_operating_temperature_changes_diode_voltage(self):
        nominal = measured("")
        hot = measured(ACTIVE[0])
        self.assertAlmostEqual(nominal, .441461635, places=6)
        self.assertAlmostEqual(hot, .320266179, places=6)
        self.assertGreater(nominal - hot, .12)
        for card in ACTIVE[1:]:
            with self.subTest(card=card):
                self.assertAlmostEqual(measured(card), hot, places=10)
        self.assertAlmostEqual(measured('* .temp"80'), nominal, places=10)

    def test_original_directive_line_and_markdown_boundaries(self):
        for card in ACTIVE:
            for start, end, md, line in (
                    ("", "", False, 3), (".netlist\n", "\n.end", False, 4),
                    ("# Circuit\n```spice\n", "\n```", True, 5)):
                with self.subTest(card=card, line=line), self.assertRaisesRegex(
                        ValueError, rf"temperature \(\.temp\) on line {line}\b"):
                    analyze_netlist((start + BASE + "\n" + card + end).encode(), markdown=md)
            with self.subTest(outside=card), self.assertRaisesRegex(
                    ValueError, r"outside the netlist block on line 5\b"):
                analyze_netlist(("```spice\n" + BASE + "\n```\n" + card).encode(), markdown=True)
        source = analyze_netlist(BASE.encode())["source"]
        for card in ('* .temp"80', '.options reltol=1e-6 ; .temp"80'):
            self.assertEqual(analyze_netlist((BASE + "\n" + card).encode())["source"], source)

    def test_real_http_routes_refuse_before_export(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist", "/wdf"):
                    with self.subTest(mount=mount, route=route), closing(
                            HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as conn:
                        conn.request("POST", mount + route, (BASE + '\n.temp"80').encode(),
                                     {"Content-Type": "text/plain"})
                        reply = conn.getresponse()
                        body = reply.read()
                        self.assertEqual(reply.status, 422, body[:300])
                        self.assertIn(b"temperature (.temp) on line 3", body)
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
