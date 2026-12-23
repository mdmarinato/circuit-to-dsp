"""Topology-only connector tests; never vendor the external schematic."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from threading import Thread
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as xml

from app import ConverterHandler
from circuit2vult.kicad_attenuator import JACK, RESISTOR, inspect_attenuator


def example():
    root = xml.fromstring("<export><design><sheet/></design><components/><libparts/><nets/></export>")
    definitions = {JACK: ("T", "S", "TN"), RESISTOR: ("1", "2")}
    for (lib, part), pins in definitions.items():
        entry = xml.SubElement(root.find("libparts"), "libpart", lib=lib, part=part)
        pset = xml.SubElement(entry, "pins")
        for pin in pins:
            xml.SubElement(pset, "pin", num=pin, type="passive", name="")
    for ref, value in (("J7", "WQP-PJ398"), ("J3", "WQP-PJ398"),
                       ("R9", "2K2"), ("R4", "10K"), ("R6", "20K")):
        symbol = JACK if ref.startswith("J") else RESISTOR
        part = xml.SubElement(root.find("components"), "comp", ref=ref)
        xml.SubElement(part, "value").text = value
        xml.SubElement(part, "libsource", lib=symbol[0], part=symbol[1])
        unit = xml.SubElement(xml.SubElement(part, "units"), "unit", name="A")
        pset = xml.SubElement(unit, "pins")
        for pin in definitions[symbol]:
            xml.SubElement(pset, "pin", num=pin)
    for name, nodes in (
        ("CHASSIS_RETURN", (("J7", "S"), ("J3", "S"), ("R9", "1"))),
        ("/jack left", (("J7", "T"), ("R4", "2"))),
        ("/jack right", (("J3", "T"), ("R6", "1"))),
        ("MID", (("R4", "1"), ("R6", "2"), ("R9", "2"))),
        ("unconnected-(J7-PadTN)", (("J7", "TN"),)),
        ("unconnected-(J3-PadTN)", (("J3", "TN"),)),
    ):
        net = xml.SubElement(root.find("nets"), "net", name=name)
        for ref, pin in nodes:
            xml.SubElement(net, "node", ref=ref, pin=pin,
                           pintype="passive+no_connect" if pin == "TN" else "passive")
    return root


def data(root=None):
    return xml.tostring(example() if root is None else root)


class AttenuatorTest(unittest.TestCase):
    def test_evidence_keeps_no_connects_and_does_not_choose_direction(self):
        raw = data()
        report = inspect_attenuator(raw)
        self.assertEqual(report["source_sha256"], sha256(raw).hexdigest())
        self.assertEqual(report["status"], "topology_only")
        self.assertEqual(len(report["contacts"]), 12)
        self.assertEqual(len({contact["net"] for contact in report["contacts"]}), 6)
        self.assertEqual([opt["series_resistor"] for opt in report["tip_options"]], ["R6", "R4"])
        self.assertEqual(report["resistors"]["R9"], {"literal": "2K2", "ohms": 2200})
        self.assertEqual(report["shunt_resistor"], "R9")
        self.assertNotIn("input", report)
        self.assertNotIn("load_ohms", report)
        self.assertEqual(sum(contact["type"] == "passive+no_connect" for contact in report["contacts"]), 2)
        self.assertIsNone(inspect_attenuator(b"<export/>"))

    def test_malformed_or_electrically_different_cases_fail(self):
        raw = data()
        substitutions = [
            (b"passive+no_connect", b"passive"),
            (b'pin="TN"', b'pin="T"'),
            (b'name="unconnected-(J7-PadTN)"', b'name="unconnected-(J3-PadTN)"'),
            (b'name="unconnected-(J7-PadTN)"', b'name="Tied-normal"'),
            (b'name="/jack right"', b'name="VCC"'),
            (b'pin="S"', b'pin="T"'),
            (b'name="A"', b'name="B"'),
            (b'<value>2K2</value>', b'<value>0</value>'),
            (b'<value>2K2</value>', b'<value>NaN</value>'),
            (b'<value>2K2</value>', b'<value>20Meg</value>'),
            (b'<value>2K2</value>', b'<property name="Sim.Library" value="custom"/><value>2K2</value>'),
            (b'<value>2K2</value>', b'<property name="dnp"/><value>2K2</value>'),
        ]
        for old, new in substitutions:
            mutant = raw.replace(old, new, 1)
            with self.subTest(old=old, new=new):
                self.assertNotEqual(mutant, raw)
                with self.assertRaises(ValueError):
                    inspect_attenuator(mutant)
        root = example()
        tnet = root.find("nets/net[@name='/jack left']")
        tn = root.find("nets/net[@name='unconnected-(J7-PadTN)']")
        tnet.append(tn[0])
        root.find("nets").remove(tn)
        with self.assertRaises(ValueError):
            inspect_attenuator(data(root))

    def test_http_does_not_offer_an_export_for_native_attenuator(self):
        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with patch("app.analyze_graph", side_effect=AssertionError("Do not emit DSP")):
                    for mount in ("", "/circuit2vult"):
                        for route, body, code, expected in (
                            ("/circuit-graph", data(), 200, True),
                            ("/circuit-graph", data().replace(b'name="MID"', b'name="/jack left"', 1), 422, False),
                            ("/circuit-graph", data().replace(b"passive+no_connect", b"passive", 1), 200, False),
                            ("/convert", data(), 422, False),
                        ):
                            with self.subTest(mount=mount, route=route, code=code, expected=expected):
                                connection = HTTPConnection(*server.server_address, timeout=10)
                                try:
                                    connection.request("POST", mount + route, body,
                                                       {"Content-Type": "application/vnd.kicad.netlist+xml"})
                                    response = connection.getresponse()
                                    record = json.loads(response.read()) if code == 200 else response.read()
                                    self.assertEqual(response.status, code)
                                    if expected:
                                        self.assertIn("native_attenuator", record)
                                        self.assertEqual(record["native_topology"]["source_sha256"],
                                                         record["native_attenuator"]["source_sha256"])
                                    elif code == 200:
                                        self.assertIn("Unsupported two-jack attenuator", record["message"])
                                        self.assertNotIn("native_attenuator", record)
                                    if code == 200:
                                        self.assertFalse({"netlist", "graph", "source", "wav", "port_binding_required"} & record.keys())
                                finally:
                                    connection.close()
            finally:
                server.shutdown()
                worker.join()
