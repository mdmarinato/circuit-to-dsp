"""Verify source-bound input direction and explicit model loading."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from urllib.parse import quote
import json
import unittest

from app import ConverterHandler
from circuit2vult.kicad_attenuator import inspect_attenuator, project_attenuator
from test_kicad_attenuator import data

CASES = {
    ("J7", 100000): .1480484522207268,
    ("J7", 1000000): .1764800256698219,
    ("J3", 100000): .08849557522123895,
    ("J3", 1000000): .09792575447342651,
}


class AttenuatorModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.address = server.server_address
        cls.addClassCleanup(server.server_close)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, raw, selection, status=200, *, route="/circuit-graph", extra=None):
        headers = {"Content-Type": "application/vnd.kicad.netlist+xml",
                   "X-KiCad-Attenuator": quote(selection if isinstance(selection, str)
                                              else json.dumps(selection), safe=""), **(extra or {})}
        with _Connection(*self.address, timeout=10) as connection:
            connection.request("POST", route, raw, headers)
            response = connection.getresponse()
            payload = response.read()
            self.assertEqual(response.status, status, payload)
            if status == 200:
                return json.loads(payload)
            self.assertNotIn(b"filter_sample", payload)

    def test_direction_and_load_match_asymmetric_oracle(self):
        raw = data()
        original = inspect_attenuator(raw)
        for (jack, load), gain in CASES.items():
            with self.subTest(jack=jack, load=load):
                model = self.post(raw, {"source_sha256": original["source_sha256"],
                                        "input_jack": jack, "load_ohms": load})
                view = model["attenuator_model"]
                self.assertEqual(model["native_attenuator"], original)
                self.assertAlmostEqual(view["gain"], gain, places=13)
                self.assertEqual(view["input_jack"], jack)
                self.assertNotEqual(view["input_jack"], view["output_jack"])
                self.assertEqual(view["load_ohms"], load)
                self.assertEqual(view["netlist_sha256"], sha256(model["netlist"].encode()).hexdigest())
                self.assertEqual(view["vult_sha256"], sha256(model["vult"].encode()).hexdigest())
                by_id = {c["id"]: c for c in model["graph"]["components"]}
                self.assertEqual(by_id["rload"]["value"], load)
                self.assertEqual(by_id["rload"]["origin"]["kind"], "application_assumption")
                self.assertEqual({pin["node"] for pin in by_id["rload"]["pins"]}, {"out", "0"})
                # Preserve true pin orientation on the loaded network.
                self.assertEqual([p["node"] for p in by_id["r4"]["pins"]],
                                 ["pad", "in" if jack == "J7" else "out"])

    def test_outputs_reject_invalid_pending_selections(self):
        raw = data()
        spec = {"source_sha256": sha256(raw).hexdigest(), "input_jack": "J7", "load_ohms": 100000}
        for invalid in (None, True, "100000", 1000.5, 0, 999, 100000001, float("nan"), float("inf")):
            with self.subTest(load=invalid):
                self.post(raw, {**spec, "load_ohms": invalid}, 422)
        for invalid in ("J1", "j7", "J7 ", "J3.T"):
            with self.subTest(jack=invalid):
                self.post(raw, {**spec, "input_jack": invalid}, 422)
        self.post(raw, {"source_sha256": spec["source_sha256"], "input_jack": "J7"}, 422)
        self.post(raw, {**spec, "out": "J3"}, 422)
        self.post(raw, json.dumps(spec)[:-1] + ',"load_ohms":100000}', 422)
        self.post(raw.replace(b">10K<", b">12K<"), spec, 422)
        self.post(raw, spec, 422, route="/convert")
        self.post(raw, spec, 422, extra={"X-KiCad-Ports": quote(json.dumps(
            {"source_sha256": spec["source_sha256"], "in": "left", "out": "right", "return": "0"}), safe="")})
        with self.assertRaises(ValueError):
            project_attenuator(inspect_attenuator(raw), "J7", True)


class _Connection(HTTPConnection):
    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()
