"""Circuit-shaped directive records cannot disappear outside a selected fence."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import ac_responses


RC = "R1 in out 1k\nC1 out 0 10n"
DIODE = "R1 in out 10k\nD1 out 0 DSI"
CARDS = (
    (RC, ".options,notcshunt=1u"),
    (RC, ".optionscshunt=1u"),
    (RC, ".optionsrseries=1k"),
    (RC, '.inc, "not-loaded.lib"'),
    (RC, '.include"not-loaded.lib"'),
    (RC, '.lib, "not-loaded.lib" sec'),
    (DIODE, ".model, DSI D(IS=1e-5 N=1)"),
    (DIODE, '.model"DSI D(IS=1e-5 N=1)'),
)


def document(base, card, before, fence="```"):
    block = fence + "spice\n" + base + "\n" + fence
    return card + "\n" + block if before else block + "\n" + card


class MarkdownSpiceRecordBoundaryTests(unittest.TestCase):
    def test_attached_options_and_dependencies_cannot_disappear_outside_fence(self):
        for base, card in CARDS:
            for before in (True, False):
                for fence in ("```", "~~~~"):
                    data = document(base, card, before, fence).replace("\n", "\r\n").encode()
                    line = 1 if before else 5
                    with self.subTest(card=card, before=before, fence=fence):
                        with self.assertRaisesRegex(
                                ValueError, rf"outside the netlist block on line {line}\b") as refused:
                            analyze_netlist(data, markdown=True)
                        self.assertNotIn("not-loaded.lib", str(refused.exception))

    def test_dependency_diagnostic_does_not_echo_attached_filename(self):
        for card in ('.inc"not-loaded.lib"', '.lib,not-loaded.lib sec', '.include not-loaded.lib'):
            for md in (True, False):
                deck = RC + "\n" + card
                if md:
                    deck = "```spice\n" + deck + "\n```"
                with self.subTest(card=card, markdown=md):
                    with self.assertRaisesRegex(
                            ValueError, r"model file directive.*line " + ("4" if md else "3")) as refused:
                        analyze_netlist(deck.encode(), markdown=md)
                    self.assertNotIn("not-loaded.lib", str(refused.exception))

    def test_unrelated_markdown_prose_and_comments_preserve_source(self):
        expected = analyze_netlist(RC.encode())["source"]
        text = ("# Circuit notes\nThe .options,notcshunt=1u statement belongs to the simulator.\n"
                "* .include, not-loaded.lib is a comment\n"
                "```python\nprint('not a netlist')\n```\n"
                "```spice\n" + RC + "\n```\n"
                "See the .model card notes.\n- This is a note.\n")
        self.assertEqual(analyze_netlist(text.encode(), markdown=True)["source"], expected)

    def test_owned_include_and_custom_model_change_independent_reference(self):
        with TemporaryDirectory() as tmp:
            included = Path(tmp) / "owned.cir"
            included.write_text("R2 out 0 1k\n")
            cases = {"bare": ".netlist\n" + RC + "\n.end",
                     "attached": ".netlist\n" + RC + f'\n.inc, "{included}"\n.end'}
            measured = ac_responses(cases, [1000.])
            clean = 1 / complex(1, 2 * math.pi * .01)
            loaded = 1 / complex(2, 2 * math.pi * .01)
            self.assertAlmostEqual(abs(measured["bare"][0] - clean), 0., places=10)
            self.assertAlmostEqual(abs(measured["attached"][0] - loaded), 0., places=10)
        values = []
        for card in (".model DSI D(IS=1e-12 N=1)", ".model, DSI D(IS=1e-5 N=1)"):
            deck = ("Owned diode model comparison\nVIN in 0 DC 0 PWL(0 0 0.0001 0)\n"
                    + DIODE + "\n" + card + "\n.end\n")
            request = {"deck": deck, "stimulus": [0, 0, 0], "sample_rate": 48000.,
                       "probes": ["out"], "sweep": True}
            result = subprocess.run([sys.executable, "-m", "scripts.spice_transient_worker"],
                                    input=json.dumps(request), text=True, capture_output=True,
                                    check=True, timeout=120)
            raw = json.loads(result.stdout)
            self.assertAlmostEqual(raw["dc_in"][170], .7, places=9)
            values.append(raw["dc_out"]["out"][170])
        self.assertAlmostEqual(values[0], .441461635, places=6)
        self.assertAlmostEqual(values[1], .052044689, places=6)

    def test_hosted_markdown_routes_refuse_before_graph_or_export(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                for route in ("/circuit-graph", "/analyze", "/convert", "/netlist"):
                    for base, card in (CARDS[0], CARDS[3], CARDS[6]):
                        for before in (True, False):
                            with self.subTest(mount=mount, route=route, card=card, before=before), closing(
                                    HTTPConnection("127.0.0.1", server.server_port, timeout=5)) as conn:
                                conn.request("POST", mount + route, document(base, card, before).encode(),
                                             {"Content-Type": "text/markdown"})
                                reply = conn.getresponse()
                                body = reply.read()
                                self.assertEqual(reply.status, 422, body[:300])
                                self.assertIn(f"outside the netlist block on line {1 if before else 5}".encode(), body)
                                self.assertNotIn(b"not-loaded.lib", body)
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
