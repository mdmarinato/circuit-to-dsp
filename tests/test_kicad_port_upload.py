"""Bind exactly three native KiCad nets without loading an unconfirmed graph."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from threading import Thread
from urllib.parse import quote
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from app import ConverterHandler
from test_kicad_import import RC, BRIDGE


PORTS={"in":"/AUDIO_IN", "out":"/AUDIO_OUT", "return":"/AGND"}
XML=RC.replace(b'/IN"',b'/AUDIO_IN"').replace(b'/OUT"',b'/AUDIO_OUT"').replace(b'/GND"',b'/AGND"')


def header(data, **edits):
    spec={"source_sha256":sha256(data).hexdigest(),**PORTS,**edits}
    return quote(json.dumps(spec,ensure_ascii=False),safe="")


class KiCadPortUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        cls.address=server.server_address
        cls.addClassCleanup(server.server_close)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def request(self,data,values=(),*,code=200,path="/circuit-graph"):
        conn=HTTPConnection(*self.address,timeout=12)
        try:
            conn.putrequest("POST",path)
            conn.putheader("Content-Type","application/vnd.kicad.netlist+xml")
            conn.putheader("Content-Length",str(len(data)))
            for value in values:
                conn.putheader("X-KiCad-Ports",value)
            conn.endheaders(data)
            res=conn.getresponse()
            payload=res.read()
            self.assertEqual(res.status,code,payload)
            self.assertEqual(res.getheader("Cache-Control"),"no-store")
            return json.loads(payload) if code==200 else payload.decode()
        finally:
            conn.close()

    def topology_only(self,result):
        for key in ("graph","netlist","kind","source","kernel","c_source","wav"):
            self.assertNotIn(key,result)
        self.assertIn("native_topology",result)

    def test_requests_exact_signals_then_generates_same_netlist(self):
        with patch("circuit2vult.kicad.subprocess.run",side_effect=AssertionError("No KiCad on XML upload")):
            choices=self.request(XML)
            bound=self.request(XML,[header(XML)],path="/circuit2vult/circuit-graph")
            canonical=self.request(RC)
        self.topology_only(choices)
        self.assertEqual(set(choices["port_binding_required"]["nets"]),set(PORTS.values()))
        self.assertEqual(choices["port_binding_required"]["suggested"],{})
        self.assertEqual(choices["native_topology"]["source_sha256"],sha256(XML).hexdigest())
        self.assertEqual(bound["netlist"],canonical["netlist"])
        self.assertEqual(bound["graph"]["native_ports"],
                         {"bindings":PORTS,"source_sha256":sha256(XML).hexdigest()})
        self.assertNotIn("native_ports",canonical["graph"])
        self.assertNotIn("port_binding_required",canonical)

    def test_can_map_exact_unicode_without_case_or_whitespace_inference(self):
        label="/Áudio Entrada"
        xml=XML.replace(b"/AUDIO_IN",label.encode())
        info=self.request(xml)["port_binding_required"]
        self.assertIn(label,info["nets"])
        result=self.request(xml,[header(xml,**{"in":label})])
        self.assertEqual(result["graph"]["native_ports"]["bindings"]["in"],label)
        self.assertIn(label,result["graph"]["components"][1]["origin"]["pin_nets"].values())
        for wrong in (label.lower(),label+" ",label.removeprefix("/")):
            result=self.request(xml,[header(xml,**{"in":wrong})])
            self.topology_only(result)
            self.assertIn("existing signal nets",result["message"])

    def test_preserves_inequivalent_grounds_and_rejects_unbound_open_nodes(self):
        document=ET.fromstring(XML)
        nets=document.find("nets")
        out=nets.find("net[@name='/AUDIO_OUT']")
        pad=out.find("node[@ref='R1']")
        out.remove(pad)
        extra=ET.SubElement(nets,"net",{"name":"/Broken Wire"})
        extra.append(pad)
        result=self.request(ET.tostring(document))
        self.topology_only(result)
        self.assertNotIn("port_binding_required",result)
        self.assertIn("Open KiCad nets",result["message"])
        ground=XML.replace(b"/AGND",b"/-10V")
        result=self.request(ground)
        self.topology_only(result)
        self.assertNotIn("port_binding_required",result)
        result=self.request(ground,[header(ground,**{"return":"/-10V"})])
        self.topology_only(result)
        self.assertIn("not power rails",result["message"])

    def test_do_not_bind_unsupported_component_missing_pins_or_hard_shorts(self):
        unsupported=XML.replace(b'part="R"',b'part="LM741"')
        unpinned=XML.replace(b'<node ref="R1" pin="1" pintype="passive"/>',
                             b'<node ref="C1" pin="3" pintype="passive"/>')
        misplaced=BRIDGE.replace(b'/IN"',b'/AUDIO_IN"').replace(b'pinfunction="A"',b'pinfunction="K"')
        for document in (unsupported,unpinned,misplaced):
            result=self.request(document)
            self.topology_only(result)
            self.assertNotIn("port_binding_required",result)

    def test_header_must_match_original_bytes_and_schema(self):
        stale=header(XML)
        changed=XML.replace(b"10k",b"11k")
        self.assertIn("file changed",self.request(changed,[stale],code=422))
        self.assertIn("header",self.request(XML,[stale,stale],code=422))
        self.assertIn("header",self.request(XML,["%Z0"],code=422))
        self.assertIn("header",self.request(XML,["x"*4097],code=422))
        duplicate=quote('{"in":"/IN","in":"/OTHER"}',safe="")
        self.assertIn("header",self.request(XML,[duplicate],code=422))
        self.assertIn("three exact",self.request(XML,[header(XML,surprise=1)],code=422))
        for wrong in ({"in":PORTS["out"]},{"out":"/NOT_REAL"}):
            result=self.request(XML,[header(XML,**wrong)])
            self.topology_only(result)
            self.assertNotIn("port_binding_required",result)
