"""Implicit ngspice capacitor option must not disappear during projection."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import math
from pathlib import Path
import subprocess
import sys
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist

ROOT=Path(__file__).resolve().parents[1]
BASE=b"R1 in out 1k\nC1 out 0 10n"


class CapacitanceOptionTests(unittest.TestCase):
    def test_actual_spice_implicit_capacitance_changes_ac_response(self):
        # Subprocess isolates ngspice's inheritable option state.
        program="""
import json
from scripts.spice_decks import ac_responses
base=".netlist\\nR1 in out 1k\\nC1 out 0 10n"
result=ac_responses({"base":base+"\\n.end","extra":base+"\\n.options cshunt=1u\\n.end"},[1000.])
print(json.dumps({k:abs(v[0]) for k,v in result.items()}))
"""
        p=subprocess.run([sys.executable,"-c",program],cwd=ROOT,text=True,capture_output=True,check=True,timeout=25)
        measured=json.loads(p.stdout)
        self.assertAlmostEqual(measured["base"],1/math.sqrt(1+(2*math.pi*1000*1000*10e-9)**2),places=10)
        self.assertAlmostEqual(measured["extra"],1/math.sqrt(1+(2*math.pi*1000*1000*1.01e-6)**2),places=10)
        self.assertLess(measured["extra"],measured["base"]/5)

    def test_capacitance_option_variants_refused_with_original_line(self):
        for deck,md,line in (
            (BASE+b"\n.options cshunt=1u",False,3),
            (BASE+b"\n.OpTiO reltol=1e-6,CSHUNT = 1u",False,3),
            (b".netlist\n"+BASE+b"\n.opt reltol=1e-6\n* comment\n+ cshunt=1u\n.end",False,6),
            (BASE+b"\n.option cshunt=0",False,3),
            (b"# Notes\n"+BASE+b"\n.option cshunt=1u",False,4),
            (b".netlist\n"+BASE+b"\n.end\n.option cshunt=1u",True,5),
        ):
            with self.subTest(deck=deck),self.assertRaisesRegex(ValueError,rf"capacitance option \(cshunt\) on line {line}\b"):
                analyze_netlist(deck,markdown=md)
        reference=analyze_netlist(BASE)["source"]
        for suffix in (b"* .option cshunt=1u",b".option reltol=1e-7 ; cshunt=1u",
                       b".opt reltol=1e-7 // cshunt=1u",b".opt notcshunt=1u"):
            self.assertEqual(analyze_netlist(BASE+b"\n"+suffix)["source"],reference)

    def test_http_all_projection_routes_fail_closed(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for mount in ("","/circuit2vult"):
                for route in ("/circuit-graph","/analyze","/convert","/netlist","/wdf"):
                    with self.subTest(mount=mount,route=route),closing(HTTPConnection("127.0.0.1",server.server_port,timeout=5)) as conn:
                        conn.request("POST",mount+route,BASE+b"\n.options cshunt=1u",{"Content-Type":"text/plain"})
                        reply=conn.getresponse()
                        body=reply.read()
                        self.assertEqual(reply.status,422,body)
                        self.assertIn(b"capacitance",body)
        finally:
            server.shutdown();server.server_close();thread.join()
