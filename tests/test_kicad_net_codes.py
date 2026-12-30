"""Explicit KiCad net codes cannot contradict the names used in projection."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.circuit_graph import to_netlist
from circuit2vult.kicad import inspect_kicad_xml, read_kicad
from test_kicad_import import RC,KICAD

CODED = (RC.replace(b'<net name="/GND"', b'<net code="1" name="/GND"')
         .replace(b'<net name="/OUT"', b'<net code="2" name="/OUT"')
         .replace(b'<net name="/IN"', b'<net code="3" name="/IN"'))


class KiCadNetCodeTests(unittest.TestCase):
    def test_valid_codes_and_legacy_no_codes_keep_the_same_graph(self):
        self.assertEqual(inspect_kicad_xml(CODED), inspect_kicad_xml(RC))
        self.assertEqual(to_netlist(read_kicad(CODED)), to_netlist(read_kicad(RC)))

    def test_declared_codes_must_be_complete_canonical_and_distinct(self):
        for bad in (
            CODED.replace(b'code="2"', b'code="1"'),
            CODED.replace(b'code="2"', b'code="01"'),
            CODED.replace(b'code="2"', b'code="0"'),
            CODED.replace(b'code="2"', b'code="-2"'),
            CODED.replace(b'code="2"', b'code=""'),
            CODED.replace(b'code="2"', b'code="x"'),
            CODED.replace(b'code="2"', b'code="22222222222"'),
            CODED.replace(b'code="2" ', b''),
        ):
            for parser in (inspect_kicad_xml,read_kicad):
                with self.subTest(data=bad,parser=parser.__name__), self.assertRaisesRegex(ValueError,"net code"):
                    parser(bad)

    def test_native_authored_export_with_mutated_code_is_refused(self):
        original=(KICAD/"rc_ladder_rheostat_series.xml").read_bytes()
        inspect_kicad_xml(original)
        read_kicad(original)
        changed=original.replace(b'<net code="2"',b'<net code="1"',1)
        self.assertNotEqual(original,changed)
        for parser in (inspect_kicad_xml,read_kicad):
            with self.assertRaisesRegex(ValueError,"net code"):
                parser(changed)

    def test_http_refuses_ambiguous_topology_before_model_dispatch(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            for mount in ("","/circuit2vult"):
                with self.subTest(mount=mount),closing(HTTPConnection("127.0.0.1",server.server_port,timeout=5)) as conn:
                    conn.request("POST",mount+"/circuit-graph",CODED.replace(b'code="2"',b'code="1"'),
                                 {"Content-Type":"application/vnd.kicad.netlist+xml"})
                    reply=conn.getresponse();body=reply.read()
                    self.assertEqual(reply.status,422,body[:300])
                    self.assertIn(b"net code",body)
        finally:
            server.shutdown();server.server_close();thread.join()
