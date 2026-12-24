"""CLI proof against an existing native SW transient and route non-regression."""
from copy import deepcopy
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest

import numpy as np

from app import ConverterHandler
from circuit2vult.owned_jack import solve
from test_authored_switched_jack_transient import trace

ROOT = Path(__file__).resolve().parents[1]
DECLARATION = ROOT / "fixtures/owned-jack/loaded-contact.json"


class OwnedJackCLITests(unittest.TestCase):
    def test_cli_matches_independent_ngspice_contact_transient(self):
        encoded = subprocess.check_output([sys.executable, "-m", "circuit2vult.owned_jack",
                                           DECLARATION], cwd=ROOT, timeout=10)
        result = json.loads(encoded)
        self.assertEqual(result["source_sha256"], sha256(DECLARATION.read_bytes()).hexdigest())
        self.assertEqual(result["scope"], "owned_jack_offline_numeric_only")
        rows = result["samples"]
        self.assertEqual([r["declared_state"] for r in rows],
                         ["removed", "inserted", "inserted", "inserted", "inserted",
                          "removed", "removed", "removed"])
        times = [row["time_s"] for row in rows]
        data = trace()
        for index, key in ((2, "common_v"), (3, "tip_v")):
            np.testing.assert_allclose([r[key] for r in rows], np.interp(times, data[:, 0], data[:, index]),
                                       atol=1e-4, rtol=0)

    def test_ambiguous_or_incomplete_declarations(self):
        valid = json.loads(DECLARATION.read_bytes())
        mutations = (
            lambda x: x["terminals"].update(tip="Common"),
            lambda x: x["states"]["inserted"].update(**{"from": "tip", "to": "common"}),
            lambda x: x["states"]["removed"].update(closed=0),
            lambda x: x["events"].reverse(),
            lambda x: x["events"].append({"time_s": 0.1, "state": "inserted"}),
            lambda x: x["circuit"].pop("load_f"),
            lambda x: x["circuit"].update(load_f=float("nan")),
            lambda x: x["times_s"].insert(0, x["times_s"][0]),
        )
        for mutate in mutations:
            state = deepcopy(valid)
            mutate(state)
            with self.assertRaises(ValueError):
                solve(json.dumps(state).encode())
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            solve(b'{"schema":"owned-jack-1","schema":"owned-jack-1"}')

    def test_http_convert_does_not_export_owned_jack_declaration(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                conn = HTTPConnection(*server.server_address, timeout=5)
                try:
                    conn.request("POST", mount + "/convert", body=DECLARATION.read_bytes(),
                                 headers={"Content-Type": "text/plain"})
                    response = conn.getresponse()
                    response.read()
                    self.assertEqual(response.status, 422)
                    self.assertIsNone(response.getheader("Content-Disposition"))
                finally:
                    conn.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
