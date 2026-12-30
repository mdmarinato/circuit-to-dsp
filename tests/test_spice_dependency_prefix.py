"""ngspice resolves .inc/.lib prefixes; typed graph import must never discard them."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.circuit_graph import check_model_file_directives
from scripts.spice_decks import ac_responses

BASE="R1 in out 1k\nC1 out 0 10n"


class DependencyPrefixTests(unittest.TestCase):
    def test_authored_local_files_demonstrate_actual_ngspice_prefix_semantics(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            included=folder/"owned.cir";included.write_text("R2 out 0 1k\n")
            library=folder/"owned.lib";library.write_text(".lib sec\nR2 out 0 1k\n.endl sec\n")
            variants={"base":".netlist\n"+BASE+"\n.end"}
            for directive in (".incl",".inclu",".includ",".includefoo",".incidental"):
                variants[directive]=".netlist\n"+BASE+f'\n{directive} "{included}"\n.end'
            for directive in (".libr",".libra",".library",".libjunk"):
                variants[directive]=".netlist\n"+BASE+f'\n{directive} "{library}" sec\n.end'
            measured=ac_responses(variants,[1000.])
            baseline=1/math.sqrt(1+(2*math.pi*1000*1000*10e-9)**2)
            loaded=1/math.sqrt(4+(2*math.pi*1000*1000*10e-9)**2)
            self.assertAlmostEqual(abs(measured["base"][0]),baseline,places=10)
            for name,deck in variants.items():
                if name=="base":continue
                self.assertAlmostEqual(abs(measured[name][0]),loaded,places=10)
                with self.subTest(directive=name),self.assertRaisesRegex(ValueError,"model file"):
                    analyze_netlist(deck.encode())

    def test_raw_preflight_and_comment_controls(self):
        reference=analyze_netlist(BASE.encode())["source"]
        for d in (".InCl",".inclu",".includefoo",".INCIDENTAL",".LiBr",".library",".libjunk"):
            with self.subTest(d=d):
                data=(BASE+f'\n{d} "unresolved-file.lib"').encode()
                with self.assertRaisesRegex(ValueError,"model file"):
                    check_model_file_directives(data)
                with self.assertRaisesRegex(ValueError,"model file"):
                    analyze_netlist(data)
                self.assertEqual(analyze_netlist((BASE+f"\n* {d} ignored").encode())["source"],reference)

    def test_http_prefixes_refused_before_projection(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for mount in ("","/circuit2vult"):
                for route in ("/circuit-graph","/analyze","/convert","/netlist","/wdf"):
                    for d in (".incl",".libjunk"):
                        with self.subTest(mount=mount,route=route,d=d),closing(HTTPConnection("127.0.0.1",server.server_port,timeout=5)) as c:
                            c.request("POST",mount+route,(BASE+f'\n{d} "not-loaded.lib"').encode(),{"Content-Type":"text/plain"})
                            r=c.getresponse();body=r.read()
                            self.assertEqual(r.status,422,body[:300])
                            self.assertIn(b"model file",body)
                            self.assertNotIn(b"not-loaded.lib",body)
        finally:
            server.shutdown();server.server_close();thread.join()
