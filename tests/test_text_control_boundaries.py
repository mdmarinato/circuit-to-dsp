"""Non-SPICE line separators must not create phantom imported components."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
import unittest
import json
from pathlib import Path
import subprocess
import sys

from app import ConverterHandler
from circuit2dsp.circuit_graph import parse_netlist,to_netlist
from circuit2dsp.converter import analyze_netlist

BASE="R1 in out 1k\nC1 out 0 10n"


class ControlBoundaryTests(unittest.TestCase):
    def test_non_newline_separators_refuse(self):
        for separator in ("\v","\f","\x1c","\x1d","\x1e","\x85","\u2028","\u2029"):
            text=BASE.replace("\n",separator)
            diagnostic=f"U+{ord(separator):04X}"
            with self.subTest(separator=diagnostic):
                with self.assertRaises(ValueError) as err:
                    analyze_netlist(text.encode())
                self.assertIn(diagnostic,str(err.exception))
                with self.assertRaises(ValueError):
                    parse_netlist(text)
                with self.assertRaises(ValueError):
                    analyze_netlist(("# Notes\n"+chr(96)*3+"spice\n"+text+"\n"+chr(96)*3).encode(),markdown=True)

    def test_authored_raw_spice_vertical_tab_is_not_a_normal_record(self):
        root=Path(__file__).resolve().parents[1]
        for sep,expect in (("\n",0),("\v",1)):
            request={"deck":"Authored RC\nVIN in 0 AC 1\n"+BASE.replace("\n",sep)+"\n.end\n",
                     "frequencies":[1000.],"vectors":["v(out)"]}
            result=subprocess.run([sys.executable,"-m","scripts.spice_ac_worker"],cwd=root,
                                  input=json.dumps(request),text=True,capture_output=True,timeout=10)
            if expect==0:
                self.assertEqual(result.returncode,0,result.stderr)
            else:
                self.assertNotEqual(result.returncode,0)

    def test_line_endings_and_engineering_labels_preserved(self):
        reference=to_netlist(parse_netlist(BASE))
        for sep in ("\n","\r\n","\r"):
            self.assertEqual(to_netlist(analyze_netlist(BASE.replace("\n",sep).encode())["graph"]),reference)
        self.assertEqual(to_netlist(parse_netlist("R1 in out 1kΩ\nC1 out 0 .01µF")),
                         to_netlist(parse_netlist("R1 in out 1k\nC1 out 0 .01u")))

    def test_routes_refuse_hidden_separator(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for mount in ("","/circuit2vult"):
                for route in ("/circuit-graph","/analyze","/convert","/netlist","/wdf"):
                    with self.subTest(mount=mount,route=route),closing(HTTPConnection("127.0.0.1",server.server_port,timeout=5)) as c:
                        c.request("POST",mount+route,BASE.replace("\n","\v").encode(),{"Content-Type":"text/plain"})
                        r=c.getresponse();body=r.read()
                        self.assertEqual(r.status,422,body[:300])
                        self.assertIn(b"U+000B",body)
        finally:
            server.shutdown();server.server_close();thread.join()
