"""Check the stock KiCad rheostat bridge without inferring a free wiper."""
from copy import deepcopy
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
from circuit2dsp.converter import analyze_graph
from circuit2vult.kicad import read_kicad


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/kicad"
SERIES = (FIXTURES / "rc_ladder_rheostat_series.xml").read_bytes()
LOAD = (FIXTURES / "rc_ladder_rheostat_load.xml").read_bytes()
DIVIDER = (FIXTURES / "rc_ladder_pot_divider.xml").read_bytes()
OPEN = (FIXTURES / "rc_ladder_pot_open.xml").read_bytes()


def mutation(mutator):
    tree = ET.fromstring(SERIES)
    pot = tree.find("components/comp[@ref='RV1']")
    lib = tree.find("libparts/libpart[@part='R_Potentiometer']")
    nets = tree.find("nets")
    mutator(tree, pot, lib, nets)
    return ET.tostring(tree)


class NativeRheostat(unittest.TestCase):
    def test_controls_retain_native_numbered_pins(self):
        for data, strap, ohms in ((SERIES,"1",10000), (LOAD,"3",22000)):
            graph = read_kicad(data)
            vr, = (p for p in graph["components"] if p["kind"] == "vr")
            self.assertEqual(vr["id"], "vr1")
            self.assertEqual(vr["value"], ohms)
            self.assertEqual(vr["origin"]["reference"], "RV1")
            self.assertEqual(vr["origin"]["rheostat"], {"wiper_pin":"2","strap_pin":strap})
            self.assertEqual(vr["origin"]["pin_nets"]["2"], vr["origin"]["pin_nets"][strap])
            self.assertEqual(len(vr["origin"]["pin_nets"]), 3)
            self.assertEqual(len(vr["pins"]), 2)
            result = analyze_graph(graph, sha256(data).hexdigest(), setting=.5)
            self.assertEqual((result["kind"], result["control"]), ("rc_ladder","VR1"))
            self.assertIn("return filter_sample(x, 0.5)", result["source"])

    def test_accepts_literal_meg_in_kicad_and_undecorated_pin_names(self):
        def mutate(_,pot,lib,nets):
            pot.find("value").text = "1M"
            for net in nets:
                for node in net.findall("node[@ref='RV1']"):
                    node.set("pinfunction",node.get("pin"))
        vr = next(p for p in read_kicad(mutation(mutate))["components"] if p["kind"] == "vr")
        self.assertEqual(vr["value"], 1000000)

    def test_rejects_unsupported_contacts_models_and_values(self):
        def move(nets, number, name):
            for net in nets:
                node=net.find(f"node[@ref='RV1'][@pin='{number}']")
                if node is not None:
                    net.remove(node)
                    nets.find(f"net[@name='{name}']").append(node)
                    return
        def second(tree,pot,lib,nets):
            dup=deepcopy(pot)
            dup.set("ref","RV2")
            tree.find("components").append(dup)
        for change,reason in (
            (lambda t,p,l,n:p.find("libsource").set("lib","Other"), "stock Device"),
            (lambda t,p,l,n:ET.SubElement(p,"property",{"name":"dnp"}), "unpopulated"),
            (lambda t,p,l,n:ET.SubElement(p,"property",{"name":"Sim.Pins","value":"1=wiper 2=r0 3=r1"}), "simulation override"),
            (lambda t,p,l,n:l.find("fields/field[@name='Sim.Type']").__setattr__("text","LOG"), "simulation override"),
            (lambda t,p,l,n:l.find("pins/pin[@num='2']").set("type","output"), "pin declarations"),
            (lambda t,p,l,n:n.find(".//node[@ref='RV1'][@pin='2']").set("pinfunction","1_2"), "potentiometer pin"),
            (lambda t,p,l,n:move(n,"1","/STAGE"), "strapped to exactly one end"),
            (lambda t,p,l,n:p.find("value").__setattr__("text","0.1"), "total resistance"),
            (lambda t,p,l,n:p.find("value").__setattr__("text","Infinity"), "finite and positive"),
            (second,"one strapped potentiometer"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):
                read_kicad(mutation(change))
        with self.assertRaisesRegex(ValueError,"strapped to exactly one end"):
            read_kicad(DIVIDER)
        with self.assertRaisesRegex(ValueError,"unconnected KiCad net"):
            read_kicad(OPEN)
        with self.assertRaisesRegex(ValueError,"DTD or entity declarations"):
            read_kicad(SERIES.replace(b"<export",b"<!DOCTYPE export>\n<export",1))

    def test_hosted_xml_does_not_run_kicad_or_provide_a_fallback_dsp(self):
        with HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
            worker=Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                for data,success in ((SERIES,True),(LOAD,True),(DIVIDER,False),(OPEN,False)):
                    with patch("circuit2vult.kicad.subprocess.run",side_effect=AssertionError("No KiCad on XML upload")):
                        conn=HTTPConnection(*server.server_address,timeout=10)
                        try:
                            conn.request("POST","/circuit2vult/circuit-graph",data,
                                         {"Content-Type":"application/vnd.kicad.netlist+xml"})
                            response=conn.getresponse()
                            self.assertEqual(response.status,200)
                            result=json.load(response)
                        finally:
                            conn.close()
                    self.assertEqual(result["native_topology"]["source_sha256"],sha256(data).hexdigest())
                    if success:
                        self.assertIn("vr1",result["netlist"])
                        self.assertNotIn("rv1",result["netlist"])
                    else:
                        self.assertNotIn("netlist",result)
                        self.assertNotIn("graph",result)
                        self.assertIn("previous circuit remains active",result["message"])
            finally:
                server.shutdown()
