"""Import must not silently drop circuit records outside an explicit wrapper."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.circuit_graph import parse_text_netlist,to_netlist
from circuit2dsp.converter import analyze_netlist,pdf_circuit_graph
from circuit2vult.automatic import convert

BASE="R1 in out 1k\nC1 out 0 10n"
WRAPPED=".netlist\n"+BASE+"\n.end"
FENCE=chr(96)*3



def text_pdf(pages):
    """Minimal authored selectable-text PDF; no external PDF writer dependency."""
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",b"",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids=[]
    for lines in pages:
        page_id=len(objects)+1
        stream_id=page_id+1
        kids.append(f"{page_id} 0 R")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {stream_id} 0 R >>".encode("ascii"))
        parts=["BT /F1 12 Tf 50 740 Td"]
        for line in lines:
            escaped=line.replace(chr(92),chr(92)*2).replace("(",chr(92)+"(").replace(")",chr(92)+")")
            parts.append(f"({escaped}) Tj 0 -16 Td")
        parts.append("ET")
        stream="\n".join(parts).encode("ascii")
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"\nendstream")
    objects[1]=f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(kids)}] >>".encode("ascii")
    pdf=bytearray(b"%PDF-1.4\n")
    offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(pdf));pdf.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for off in offsets[1:]:pdf.extend(f"{off:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return BytesIO(pdf)


class TextBlockBoundaryTests(unittest.TestCase):
    def test_plain_wrapper_refuses_exterior_active_records(self):
        for text,line in ((WRAPPED+"\nR2 out 0 2k",5),("R2 out 0 2k\n"+WRAPPED,1),
                          (WRAPPED+"\n.end",5),(WRAPPED+"\n.temp 70",5)):
            with self.subTest(text=text),self.assertRaisesRegex(ValueError,rf"line {line}\b"):
                analyze_netlist(text.encode())
        self.assertEqual(to_netlist(parse_text_netlist("* authored\n"+WRAPPED+"\n* done")),
                         to_netlist(parse_text_netlist(BASE)))

    def test_nested_or_unclosed_wrapper_refused(self):
        for text,line in ((".netlist\n"+BASE,1),(".netlist\n.netlist\n"+BASE+"\n.end",2),
                          (WRAPPED+"\n.netlist\n"+BASE,5)):
            with self.subTest(text=text),self.assertRaisesRegex(ValueError,rf"line {line}\b"):
                analyze_netlist(text.encode())

    def test_markdown_keep_prose_not_circuit_records(self):
        safe="# Notes\nR1 is a resistor.\n"+WRAPPED+"\nFooter"
        graph=parse_text_netlist(safe,markdown=True)
        self.assertEqual(to_netlist(graph),to_netlist(parse_text_netlist(BASE)))
        self.assertEqual([p["origin"]["line"] for p in graph["components"]],[4,5])
        for text in ("# Notes\n"+WRAPPED+"\nR2 out 0 2k",
                     "Rload out 0 8k\n"+WRAPPED,
                     FENCE+"spice\n"+WRAPPED+"\nR2 out 0 2k\n"+FENCE,
                     FENCE+"spice\n"+BASE+"\n"+FENCE+"\nR2 out 0 2k",
                     "V1 in 0 AC 1\n"+WRAPPED):
            with self.subTest(text=text),self.assertRaisesRegex(ValueError,"outside"):
                parse_text_netlist(text,markdown=True)

    def test_selectable_pdf_preserves_provenance_and_refuses_exterior_card(self):
        valid=text_pdf([["Heading",".netlist","R1 in out 1k"],["C1 out 0 10n",".end","Footer"]])
        graph=pdf_circuit_graph(valid)
        self.assertEqual([p["origin"] for p in graph["components"]],
                         [{"kind":"pdf_text","page":1,"line":3},{"kind":"pdf_text","page":2,"line":1}])
        invalid=text_pdf([["Heading",".netlist","R1 in out 1k"],["C1 out 0 10n",".end","R2 out 0 2k"]])
        with self.assertRaisesRegex(ValueError,"outside"):
            pdf_circuit_graph(invalid)

    def test_local_http_and_cli_refuse_ignored_extra_resistor(self):
        data=(WRAPPED+"\nR2 out 0 2k").encode()
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            source=folder/"extra.cir"
            dest=folder/"out"
            source.write_bytes(data)
            with self.assertRaises(ValueError):
                convert(source,dest)
            self.assertFalse(dest.exists())
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for mount in ("","/circuit2vult"):
                for route in ("/circuit-graph","/analyze","/convert","/netlist","/wdf"):
                    with self.subTest(mount=mount,route=route),closing(HTTPConnection("127.0.0.1",server.server_port,timeout=10)) as conn:
                        conn.request("POST",mount+route,data,{"Content-Type":"text/plain"})
                        reply=conn.getresponse()
                        body=reply.read()
                        self.assertEqual(reply.status,422,body)
                        self.assertIn(b"outside",body)
        finally:
            server.shutdown();server.server_close();thread.join()
