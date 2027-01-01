"""Original BMC114 source identity and strict raster refusal."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from threading import Thread
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call
HASHES={"index.html":"6908b60e7a37f574592431d5125db62dc2a03422ed498f4b8f4d879073c9f6c6",
        "documentation.pdf":"db23d4e4febaada610380aca18397775eb202f6effc76242a692f990c0c0e0b2"}
def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Original source missing")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=d:raise ValueError("Pinned source differs")
        out[n]=b
    return out
def measure(directory):
    import fitz
    d=pinned(directory)
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC114. Diode Break Wave Shaper","1N60P 10","1N4733 2","For 15V system builds, replace with 270K","PCV – tip of Break CV Jack","OUT – tip of output jack"):
        if phrase not in s:raise ValueError("Original source text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=5:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC114_original_five_diode_clipped_bands_parallel_attenuverters",
        "source_sha256":HASHES,"pages":5,"author_pdf":results,"bands":[-2,-1,0,1,2],
        "bom_clipping_diodes":{"1N60P":10,"1N4733":2},"bom_opamps":{"TL074":2,"TL072":1},
        "drawn_break_feed_ohm_12v":200000,"author_bom_break_feed_ohm_15v":270000,
        "physical_diode_models_knob_tapers_and_board_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
