"""Pin original BMC050 source and retain text/drawing sample-tap conflict."""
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
HASHES={"index.html":"c3a7191ba1b32b08def6b920baa24b587d8ae414ad7430ba78f57c61f3257fdf",
        "documentation.pdf":"f7dbd7dd9a703ef3498ec47f8b6377a88f75c3d50779bb1c424460af5b6e5d1d"}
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
    original=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("Last updated 6-11-17","The PCB is 70mm x 38mm","TL072 1 8 pin DIP packaging","CD4066 1 14 pin DIP packaging","1K ohm 6","100K ohm 2","B1M 1","output of the buffer goes through a 1K resistor to the direct output wirepad, and then to the signal input of the CD4066 analog switch."):
        if phrase not in original:raise ValueError("Original text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=4:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC050_original_source_review_with_visible_sample_tap_disagreement",
            "source_sha256":HASHES,"revision_date":"2017-06-11","pages":4,"author_pdf":results,
            "output_wirepads":["D","S","G","T"],"visible_sample_tap":{"drawing":"buffer_before_1k_D_output_resistor","prose":"D_wirepad_after_1k_resistor","actual":None},
            "CD4066_visible_switch_roles":{"trigger":[4,3,5],"sample":[8,9,6],"supply":[14,7]},"CD4066_unshown_pins":[1,2,10,11,12,13],
            "actual_board_connections_qualified":False,"actual_switch_threshold_leakage_and_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
