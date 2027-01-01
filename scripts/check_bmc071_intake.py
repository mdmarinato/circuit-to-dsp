"""Pinned BMC071 dual latch source and conflicting capacitor populations."""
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
HASHES={"index.html":"03eb98d144f4e7badbde386c6525c20a1388f34ef946b1bd0d800e0012d6ae09",
        "documentation.pdf":"88b19d3655d89b9e0b0c807d1679484df8adcfb7e107332684848097e810fd61"}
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
    if b"BMC71 Dual SR Latches" not in d["index.html"]:raise ValueError("Author page differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC071. 4HP Dual Latch","two SR type latches","Each input jack connects to a .01uf capacitor",
                   "threshold of .12V","CD4001 1 14 pin DIP package",".1uf 7 cheap ceramic disc.",
                   "additional .01uf capacitors","does not show connections to ground"):
        if phrase not in s:raise ValueError("Original source differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=4:raise ValueError("Unexpected source pages")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified source unexpectedly accepted")
    return {"scope":"BMC071_original_dual_SR_latch_and_capacitor_population_conflict",
            "source_sha256":HASHES,"pages":4,"author_pdf":results,"source_logic":"CD4001 NOR","author_nominal_gate_high_v":5.,
            "source_input_rc_resistor_ohm":100000,"source_drawn_ceramic_f":1e-8,"source_BOM_ceramic_f":1e-7,
            "drawn_input_time_constant_s":.001,"BOM_input_time_constant_s":.01,"ceramic_capacitor_conflict":True,
            "source_threshold_nominal_v":.12,"ideal_divider_at_12v":12/101,
            "actual_fitted_capacitors_simultaneous_set_reset_resolution_and_initial_state_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
