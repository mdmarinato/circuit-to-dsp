"""Do not project a literal model when its declared pin evidence contradicts it."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from xml.etree import ElementTree as ET

from app import ConverterHandler
from circuit2dsp.circuit_graph import to_netlist
from circuit2vult.automatic import convert
from circuit2vult.kicad import KiCadConversionBlocked, read_kicad
from test_kicad_import import RC, BRIDGE, KICAD

PINS = b'<pin num="1" type="passive"/><pin num="2" type="passive"/>'
EXTRA = b'<pin num="3" type="power_in" name="PWR"/>'


def library(pins):
    return RC.replace(b'<nets>', b'<libparts><libpart part="R"><pins>' + pins
                      + b'</pins></libpart></libparts><nets>')


class KiCadLiteralPinDeclarationsTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("kicad-cli"), "KiCad CLI unavailable")
    def test_real_extra_pin_cannot_disappear_when_contact_is_missing(self):
        src = (KICAD/"rc.kicad_sch").read_text()
        pin = ('(pin passive line (at 0 -3.81 90) (length 1.27) '
               '(name "~" (effects (font (size 1.27 1.27)))) '
               '(number "2" (effects (font (size 1.27 1.27)))))')
        extra = ('(pin power_in line (at 3.81 0 180) (length 1.27) '
                 '(name "PWR" (effects (font (size 1.27 1.27)))) '
                 '(number "3" (effects (font (size 1.27 1.27)))))')
        self.assertEqual(src.count(pin), 1)
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = os.environ.copy()
            for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
                directory = work/key
                directory.mkdir()
                env[key] = str(directory)
            file, xml = work/"three.kicad_sch", work/"three.xml"
            file.write_text(src.replace(pin, pin+extra))
            subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                            "-o", str(xml), str(file)], env=env, capture_output=True, check=True, timeout=30)
            root = ET.fromstring(xml.read_bytes())
            r1 = root.find("components/comp[@ref='R1']")
            self.assertEqual([p.get("num") for p in r1.findall("units/unit/pins/pin")], ["1", "2", "3"])
            self.assertEqual(root.find("libparts/libpart[@part='R']/pins/pin[@num='3']").get("type"),"power_in")
            nets = root.find("nets")
            matches = [net for net in nets if any(node.get("ref")=="R1" and node.get("pin")=="3"
                                                  for node in net.findall("node"))]
            self.assertEqual(len(matches),1)
            self.assertTrue(matches[0].get("name").startswith("unconnected-"))
            # Simulate an incomplete XML export while retaining the explicit
            # library and instance declaration of the missing third contact.
            nets.remove(matches[0])
            with self.assertRaisesRegex(KiCadConversionBlocked, "two-passive-pin"):
                read_kicad(ET.tostring(root))

    def test_declared_passive_and_diode_pin_contradictions(self):
        valid = library(PINS)
        self.assertEqual(to_netlist(read_kicad(valid)), to_netlist(read_kicad(RC)))
        fixtures = (
            library(PINS+EXTRA),
            library(PINS.replace(b'num="2"', b'num="1"')),
            library(PINS.replace(b'num="2" type="passive"', b'num="2" type="power_in"')),
            library(b'<pin num="1" type="passive"/>'),
            valid.replace(b'</libparts>', b'<libpart part="R"><pins>'+PINS+b'</pins></libpart></libparts>'),
            RC.replace(b'<libsource part="R"/>', b'<units><unit><pins><pin num="1"/><pin num="2"/>'
                       b'<pin num="3"/></pins></unit></units><libsource part="R"/>'),
            BRIDGE.replace(b'<nets>', b'<libparts><libpart part="D_Schottky"><pins>'
                           b'<pin num="1" name="A" type="passive"/><pin num="2" name="K" type="passive"/>'
                           b'</pins></libpart></libparts><nets>'),
        )
        for data in fixtures:
            with self.subTest(data=data):
                with self.assertRaises(KiCadConversionBlocked) as err:
                    read_kicad(data)
                self.assertEqual(err.exception.diagnostic["code"], "unsupported_literal_pins")

    def test_cli_does_not_publish_inconsistent_pin_metadata(self):
        with TemporaryDirectory() as tmp:
            path, out = Path(tmp)/"source.xml", Path(tmp)/"out"
            path.write_bytes(library(PINS+EXTRA))
            with self.assertRaisesRegex(ValueError, "two-passive-pin"):
                convert(path,out)
            self.assertFalse(out.exists())

    def test_http_reports_native_topology_only(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            for mount in ("","/circuit2vult"):
                with self.subTest(mount=mount),closing(HTTPConnection("127.0.0.1",server.server_port,timeout=5)) as conn:
                    conn.request("POST",mount+"/circuit-graph",library(PINS+EXTRA),
                                 {"Content-Type":"application/vnd.kicad.netlist+xml"})
                    reply=conn.getresponse();body=json.loads(reply.read())
                    self.assertEqual(reply.status,200)
                    self.assertEqual(set(body),{"native_topology","message","native_diagnostic"})
                    self.assertEqual(body["native_diagnostic"]["code"],"unsupported_literal_pins")
                    self.assertEqual(body["native_diagnostic"]["reference"],"R1")
        finally:
            server.shutdown();server.server_close();thread.join()
