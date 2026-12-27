"""Validate the browser's explicit KiCad ports against the canonical RC design."""

from hashlib import sha256
from http.server import HTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import ConverterHandler
from circuit2vult.kicad import export_xml
from circuit2vult.validate import compare_filter


# Separate literal reference, not the browser graph after selecting roles.
REFERENCE=".netlist\nR1 in out 10k\nC1 out 0 100n\n.end"


if __name__=="__main__":
    with HTTPServer(("127.0.0.1",0),ConverterHandler) as server, TemporaryDirectory() as folder:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        work=Path(folder)
        fixture=work/"native.xml"
        fixture.write_bytes(export_xml((ROOT/"fixtures/kicad/rc.kicad_sch").read_bytes()))
        try:
            for mount,name in (("","root"),("/circuit2vult","submount")):
                out=work/name
                out.mkdir()
                subprocess.run(["node",ROOT/"scripts/check_kicad_ports_browser.cjs",
                                f"http://127.0.0.1:{server.server_port}{mount}/",fixture,out],
                               cwd=ROOT,check=True,timeout=120)
                source=(out/"bound.vult").read_text()
                checked=compare_filter(name,REFERENCE,source)
                assert checked.passou,checked.detalhes["errors"]
                print(json.dumps({"mount":name,"bindings":json.loads((out/"bindings.json").read_bytes()),
                                  "vult_sha256":sha256(source.encode()).hexdigest(),
                                  "errors":checked.detalhes["errors"]},indent=2))
        finally:
            server.shutdown()
