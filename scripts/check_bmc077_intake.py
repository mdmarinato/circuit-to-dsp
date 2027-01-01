"""Pinned original six-bit parallel DAC and source calibration/reference discrepancy."""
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
HASHES={"index.html":"090c281b000c73aabe453ef570f94d1479e2acfd4657b68554d2d1cb1a7ff4bf",
        "Documentation.pdf":"5b268ad409b75777f871e85cb43dfe0af2e95bfaf70973b5e2aba86b711a9450"}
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
    if b"BMC77 Parallel DAC"not in d["index.html"]:raise ValueError("Author page differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"Documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC 077. 4HP Parallel digital to analog converter (DAC)","6-bit digital to analog converter","least-significant bit was 1/12th of a volt (0.0834V)",
                   "divide that maximum voltage by 64","R/2R ladder composed of 100K and 200K","connects to pin 7 of the op-amp",
                   "CD4050 1 16 pin DIP","does not show the ground fill plane"):
        if phrase not in s:raise ValueError("Original source differs: "+phrase)
    with fitz.open(stream=d["Documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=5:raise ValueError("Unexpected source pages")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["Documentation.pdf"],"application/pdf")for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified source unexpectedly accepted")
    return {"scope":"BMC077_original_6bit_DAC_and_calibration_source_boundary",
            "source_sha256":HASHES,"pages":5,"author_pdf":results,"bits":6,"code_range":[0,63],
            "source_logic":"CD4050","source_ladder_ohm":[100000,200000],"author_lsb_v_prose":.0834,
            "one_twelfth_v":1/12,"ideal_unamplified_5v_LSB":5/64,"ideal_full_code_63_unamplified_v":5*63/64,
            "source_feedback_pot_ohm":100000,"source_100k_feedback_ground_prose_pin":7,"source_drawn_ground_feedback_pin":2,
            "source_pin_reference_conflict":True,"actual_fitted_buffer_levels_ladder_tolerance_trim_pins_and_physical_accuracy_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
