"""Pinned BMC069 gate to trigger original source and explicit review boundary."""
import argparse
import json
import math
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from threading import Thread
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call
HASHES={"index.html":"40db74084afdee04a93e78dbfc68cf5e371bad19b4e25f474a585ae3715851ed",
        "documentation.pdf":"ff47e1ff8cbba51c55360fe73e1410efb6dd1fb92049809751f182b8a3bc485b"}
def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Original source missing: "+n)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=d:raise ValueError("Pinned original differs: "+n)
        out[n]=b
    return out
def measure(directory):
    import fitz
    d=pinned(directory)
    if b"BMC69 Gate To Trigger" not in d["index.html"]:raise ValueError("Author page differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC069. Gate To Trigger Converter","Trigger length is ~1ms","switch on the second channel's input jack is connected to the tip of the first channel",
                   "100K/1K voltage dividers","TL074 1 8 Pin DIP","14 pin DIP socket","PJ-323M","does not show connections to ground"):
        if phrase not in s:raise ValueError("Original source differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=4:raise ValueError("Unexpected source pages")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified source unexpectedly accepted")
    threshold=12/101;tau=100000*1e-8
    return {"scope":"BMC069_original_two_channel_gate_to_trigger_and_source_review_boundary","source_sha256":HASHES,"pages":4,"author_pdf":results,
            "author_nominal_trigger_length_s":.001,"author_nominal_high_v":5.,"source_input_RC_s":tau,"ideal_threshold_at_12v":threshold,
            "isolated_ideal_5v_step_above_threshold_s":tau*math.log(5/threshold),
            "bom_TL074_note":"8 Pin DIP","bom_socket_note":"14 pin DIP","source_package_discrepancy":True,
            "actual_TL074_comparator_and_physical_trigger_duration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
