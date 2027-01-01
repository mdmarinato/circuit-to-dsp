"""Pin original four-channel full-wave doubler and preserve source discrepancies."""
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
HASHES={"index.html":"c0233b392403cf11ca6312d529919ae74917bbba6bc7fef3feeea92b7206fcf5",
        "documentation.pdf":"f5a10429c970c3a5475f5c7fc37b302198d54e34cd62c68ad27458afd435bce3"}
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
    for phrase in ("four triangle frequency doubling circuits","AC coupled on the input and output","TL074 2 14 pin DIP package","1N4148 8 Or other switching diode","330K 4",".1uf 4 cheap ceramic disc.","Additional .01uf capacitors","PCB is designed around these jacks: PJ-323M","does not show connections to ground"):
        if phrase not in s:raise ValueError("Original source text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=4:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC082_original_four_channel_doubler_source_review_only",
            "source_sha256":HASHES,"author_pdf":results,"pages":4,"channel_count":4,
            "visible_jack_normals":[["OUT1","IN2"],["OUT2","IN3"],["OUT3","IN4"]],
            "input_output_coupling_each_f":10e-6,"bypass_discrepancy":{"drawing_and_prose_f":1e-8,"BOM_f":1e-7,"count":4,"actual":None},
            "diode_BOM":"1N4148 or other switching diode","jack_candidate":"PJ-323M","PCB_render_omits_ground_connections":True,
            "actual_diode_orderable_package_and_jack_mapping_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
