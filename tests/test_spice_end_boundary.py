"""ngspice terminators with attached punctuation must not hide active records."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import subprocess
import sys
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

import numpy as np

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import ac_responses, diode_probes

ROOT = Path(__file__).resolve().parents[1]
BASE = "R1 in out 1k\nC1 out 0 10n"
EXTRA = "R2 out 0 1k"
TERMINATORS = (".end;comment", ".end()", ".END,$comment", ".end*", ".end//comment",
               ".end+", ".end-", '.end"')


class SpiceEndBoundaryTests(unittest.TestCase):
    def test_actual_ngspice_terminates_before_later_load(self):
        for row in (*TERMINATORS, ".endc"):
            deck = "Authored RC\nVIN in 0 AC 1\n" + BASE + "\n" + row + "\n" + EXTRA + "\n.end\n"
            request = {"deck": deck, "frequencies": [1000.], "vectors": ["v(out)"]}
            proc = subprocess.run([sys.executable, "-m", "scripts.spice_ac_worker"],
                                  cwd=ROOT, input=json.dumps(request), text=True,
                                  capture_output=True, timeout=10, check=True)
            response = abs(complex(*json.loads(proc.stdout)[0][0]))
            with self.subTest(row=row):
                self.assertAlmostEqual(response, .4997534423819311 if row == ".endc" else .998031904503645,
                                       places=12)

    def test_flat_and_wrapped_import_refuse_active_content_after_terminator(self):
        for row in TERMINATORS:
            for prefix, suffix, markdown, line in (
                ("", "", False, 3),
                (".netlist\n", "\n.end", False, 4),
                ("```spice\n", "\n```", True, 4),
            ):
                text = prefix + BASE + "\n" + row + "\n" + EXTRA + suffix
                with self.subTest(row=row, prefix=prefix), self.assertRaisesRegex(
                    ValueError, rf"after \.end on line {line}.*line {line+1}"
                ):
                    analyze_netlist(text.encode(), markdown=markdown)
            reference = analyze_netlist(BASE.encode())["source"]
            self.assertEqual(analyze_netlist((BASE + "\n" + row + "\n* note").encode())["source"], reference)
        loaded = analyze_netlist((BASE + "\n" + EXTRA).encode())["source"]
        self.assertEqual(analyze_netlist((BASE + "\n.endc\n" + EXTRA).encode())["source"], loaded)

    def test_decorated_terminator_outside_markdown_block_is_not_prose(self):
        with self.assertRaisesRegex(ValueError, r"outside the netlist block on line 2"):
            analyze_netlist(("# Notes\n.end;comment\n```spice\n" + BASE + "\n```").encode(), markdown=True)

    def test_reference_envelope_refuses_early_decorated_terminator(self):
        stimulus = np.r_[0., np.full(31, .25)]
        for row in TERMINATORS:
            deck = ".netlist\n" + BASE + "\n" + row + "\n" + EXTRA + "\n.end"
            with self.subTest(row=row), patch("scripts.spice_decks.subprocess.run") as worker:
                with self.assertRaisesRegex(ValueError, r"complete.*\.netlist.*\.end"):
                    ac_responses({"bad": deck}, [1000.])
                with self.assertRaisesRegex(ValueError, r"complete.*\.netlist.*\.end"):
                    diode_probes(deck, stimulus, 48000, ("out",), sweep=False)
                worker.assert_not_called()

    def test_http_all_routes_refuse_active_content_after_decorated_end(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            for mount in ("","/circuit2vult"):
                for route in ("/circuit-graph","/analyze","/convert","/netlist","/wdf"):
                    with self.subTest(mount=mount,route=route),closing(
                        HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                    ) as conn:
                        conn.request("POST",mount+route,(BASE+"\n.end;comment\n"+EXTRA).encode(),
                                     {"Content-Type":"text/plain"})
                        reply=conn.getresponse()
                        body=reply.read()
                        self.assertEqual(reply.status,422,body[:300])
                        self.assertIn(b"after .end",body)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
