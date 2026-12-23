"""Native timer pair bridge: exact translation, explicit roles and fail-closed controls."""

import base64
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from app import ConverterHandler
from circuit2vult.kicad_timer_pair import timer_pair_kicad_artifacts
from circuit2vult.timer_pair_audio import timer_pair_artifacts

ROOT = Path(__file__).resolve().parents[1]
XML = (ROOT / "fixtures/kicad/two_timer.xml").read_bytes()
CIR = (ROOT / "fixtures/factory/two-timer-oscillator.cir").read_bytes()


def mutate(fn):
    root = ET.fromstring(XML)
    fn(root)
    return ET.tostring(root, encoding="utf-8")


def part(root, ref="U2"):
    return root.find(f"components/comp[@ref='{ref}']")


def move(root, ref, pin, destination):
    locator = f"node[@ref='{ref}'][@pin='{pin}']"
    old = next(n for n in root.findall("nets/net") if n.find(locator) is not None)
    contact = old.find(locator)
    old.remove(contact)
    root.find(f"nets/net[@name='/{destination}']").append(contact)


def remove_annotations(root):
    for symbol in root.findall("components/comp"):
        for container, selector in [(symbol, "property"), (symbol.find("fields"), "field")]:
            for entry in container.findall(f"{selector}[@name='C2DSP_TIMER']"):
                container.remove(entry)


class KiCadTimerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        srv = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(srv.server_close)
        cls.addr = srv.server_address
        worker = Thread(target=srv.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(srv.shutdown)

    def post(self, data, mount=""):
        conn = HTTPConnection(*self.addr, timeout=10)
        try:
            conn.request("POST", mount + "/circuit-graph", data,
                         {"Content-Type": "application/vnd.kicad.netlist+xml"})
            res = conn.getresponse()
            self.assertEqual(res.getheader("Cache-Control"), "no-store")
            return res.status, res.read()
        finally:
            conn.close()

    def test_upload_asserts_native_identity_and_exact_artifacts(self):
        direct = timer_pair_artifacts(CIR)
        for mount in ("", "/circuit2vult"):
            with patch("circuit2vult.kicad.subprocess.run", side_effect=AssertionError("No KiCad on upload")):
                status, body = self.post(XML, mount)
            self.assertEqual(status, 200, body)
            result = json.loads(body)
            self.assertEqual(result["kind"], "generated_timer_pair")
            self.assertEqual(result["source_format"], "kicad_xml")
            native = result["native_topology"]
            self.assertEqual((native["components"], native["nets"], native["pin_contacts"]), (8, 7, 24))
            hashes = result["source_sha256"], result["translated_netlist_sha256"]
            self.assertEqual(hashes[0], sha256(XML).hexdigest())
            self.assertEqual(hashes[1], sha256(result["translated_netlist"].encode("ascii")).hexdigest())
            self.assertNotEqual(*hashes)
            nets = result["native_pin_nets"]
            self.assertEqual(nets["U1"]["4"], nets["U2"]["3"])
            self.assertEqual(nets["U2"]["5"], nets["V1"]["1"])
            self.assertEqual(nets["U2"]["6"], nets["V1"]["2"])
            self.assertEqual(result["c_source"], direct["c_source"])
            self.assertEqual(base64.b64decode(result["wav"]), base64.b64decode(direct["wav"]))

    def test_same_reference_becomes_timing_variant_not_just_different_hash(self):
        changed = mutate(lambda root: setattr(part(root, "R3").find("value"), "text", "20k"))
        source, update = timer_pair_kicad_artifacts(XML), timer_pair_kicad_artifacts(changed)
        self.assertEqual((source["trigger_division"], update["trigger_division"]), (2, 1))
        self.assertEqual(source["native_pin_nets"], update["native_pin_nets"])
        self.assertNotEqual(source["wav_sha256"], update["wav_sha256"])
        self.assertNotEqual(source["c_sha256"], update["c_sha256"])

    def test_unannotated_xml_remains_topology_only(self):
        neutral = mutate(remove_annotations)
        self.assertIsNone(timer_pair_kicad_artifacts(neutral))
        status, body = self.post(neutral)
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertIn("native_topology", payload)
        self.assertNotIn("kind", payload)
        self.assertNotIn("wav", payload)

    def test_reject_ambiguous_annotation_or_wrong_topology(self):
        def bogus_role(root):
            root.find("nets/net/node[@ref='U2'][@pin='3']").set("pinfunction", "RESET_3")
        def hidden_pin(root):
            ET.SubElement(root.find("libparts/libpart[@part='IdealOneShot']/pins"),
                          "pin", {"num": "7", "name": "EXTRA", "type": "passive"})
        def extra_unit(root):
            ET.SubElement(part(root).find("units"), "unit", {"name": "B"})
        def remove_contact(root):
            net = root.find("nets/net[@name='/vcc']")
            node = net.find("node[@ref='U2'][@pin='5']")
            net.remove(node)
        def mixed_field(root):
            ET.SubElement(part(root), "property", {"name": "Sim.Model", "value": "VendorModel"})
        def liar(root):
            part(root).find("property[@name='C2DSP_TIMER']").set("value", "ASTABLE")
        def swap_polarities(root):
            move(root, "V1", "1", "GND")
            move(root, "V1", "2", "vcc")
        for control in (
                lambda r: move(r, "U2", "3", "timing"), lambda r: move(r, "U2", "5", "GND"),
                swap_polarities, bogus_role, hidden_pin, extra_unit, remove_contact, mixed_field, liar,
                lambda r: ET.SubElement(part(r, "R3"), "value"),
                lambda r: setattr(part(r, "R3").find("value"), "text", "not-a-literal"),
        ):
            with self.subTest(control=control.__name__):
                with patch("circuit2vult.kicad.subprocess.run", side_effect=AssertionError("No KiCad on upload")):
                    status, reply = self.post(mutate(control))
                self.assertEqual(status, 422, reply)
                self.assertIn(b"Unsupported KiCad two-timer oscillator", reply)
                self.assertNotIn(b"c_source", reply)

    def test_reject_dtd_before_parsing_candidate(self):
        status, response = self.post(b"<!DOCTYPE export>" + XML.split(b"?>", 1)[1])
        self.assertEqual(status, 422, response)
        self.assertIn(b"DTD", response)
