"""Check the supported subset of passive CircuitJS drawings."""
import json
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
import unittest

from app import ConverterHandler

from circuit2dsp.circuitjs import passive_lines
from circuit2dsp.converter import analyze_netlist

FILTER = """$ 1 5e-6 10 50 5 50
170 0 0 -10 0 3 10 1000 5 0.1
O 40 0 60 0 0
g 40 20 40 30 0
r 0 0 20 0 0 4.7E3
c 40 0 40 20 0 47e-9 0
w 40 0 30 0 0
w 20 0 30 0 0
"""


class CircuitJSTests(unittest.TestCase):
    def test_wire_union_and_si_values(self):
        rows = passive_lines(FILTER).splitlines()
        self.assertEqual(rows[4:6], ["r1 in out 4700", "c1 out 0 0.000000047"])
        self.assertEqual(analyze_netlist(FILTER.encode())["source"],
                         analyze_netlist(b"R1 in out 4700\nC1 out 0 0.000000047")["source"])

    def test_reject_ambiguous_or_lossy_conversion(self):
        for source in (FILTER + "g 40 20 40 30 0", FILTER + "w 0 0 40 0 0",
                       FILTER + "d 0 0 40 20 0", FILTER.replace("47e-9 0", "47e-9 1"),
                       FILTER.replace("4.7E3", "NaN"), FILTER.replace("4.7E3", "1e100000"),
                       FILTER.replace("w 20 0", "w 21 0")):
            with self.subTest(source=source), self.assertRaises(ValueError):
                passive_lines(source)


    def test_studio_typed_native_passive_matches_plain_text(self):
        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                def upload(path, raw, content_type):
                    connection = HTTPConnection(*server.server_address, timeout=8)
                    try:
                        connection.request("POST", path, raw, {"Content-Type": content_type})
                        response = connection.getresponse()
                        return response.status, response.read()
                    finally:
                        connection.close()

                typed = "application/vnd.circuitjs.text"
                for mount in ("", "/circuit2vult"):
                    with self.subTest(mount=mount):
                        graph = mount + "/circuit-graph"
                        raw = FILTER.encode()
                        status, expected = upload(graph, raw, "text/plain")
                        self.assertEqual(status, 200, expected)
                        observed, body = upload(graph, raw, typed)
                        self.assertEqual(observed, 200, body)
                        result = json.loads(body)
                        self.assertEqual(result, json.loads(expected))
                        self.assertIn("r1 in out 4700", result["netlist"])
                        status, compiled = upload(
                            mount + "/convert", result["netlist"].encode(), "text/plain")
                        self.assertEqual(status, 200, compiled)
                        for path, refused in (
                            (graph, raw.replace(b"47e-9 0", b"47e-9 1")),
                            (graph, b"R1 in out 4700\nC1 out 0 47n"),
                            (mount + "/convert", raw),
                        ):
                            status, body = upload(path, refused, typed)
                            self.assertEqual(status, 422, body)
                            self.assertNotIn(b'"vult"', body)
            finally:
                server.shutdown()
                worker.join()
