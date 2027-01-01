"""Pinned original BMC070 source, retaining the threshold prose disagreement."""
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
HASHES={"index.html":"5eb06ed6236cdf5d28c15c6b1b6d0c5126ccccdca68da322ccf7717cc54e9a55",
        "documentation.pdf":"bb6c85108f5c5f794975cc59a5a894ad0774193510e5f9ebd4503d1603fbe8dc"}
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
    if b"BMC 70 Trigger To Gate Converter" not in d["index.html"]:raise ValueError("Author page differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC070. Trigger To Gate Converter","approximately five milliseconds to five seconds",
                   "threshold set at .012V by a 100K/1K resistor pair","replace the 2.7K with a 3.3K",
                   "capacitor discharges through a 100K resistor","TL074 1 8 pin DIP package","14 pin DIP socket"):
        if phrase not in s:raise ValueError("Original source differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=5:raise ValueError("Unexpected source pages")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified source unexpectedly accepted")
    return {"scope":"BMC070_original_trigger_to_gate_source_threshold_and_timing_boundary",
            "source_sha256":HASHES,"pages":5,"author_pdf":results,"author_gate_duration_s_approx":[.005,5.],
            "author_nominal_output_v":5.,"author_threshold_prose_v":.012,"source_divider_ohm":[100000,1000],
            "ideal_threshold_forced_12v":12/101,"ideal_threshold_forced_15v":15/101,"prose_threshold_conflict":True,
            "source_discharge_time_constant_s":100000*10e-6,
            "source_output_series_ohm_by_supply_v":{"12":2700,"15":3300},
            "original_quad_BOM_package":"8 pin DIP","original_socket":"14 pin DIP","source_package_discrepancy":True,
            "actual_threshold_gate_duration_and_native_graph_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
