"""Original dual comparators and four logic gates with distinct device labels."""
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
HASHES={"index.html":"90ae2b1ab2f3da88fa056d38b9e1c238b5bb8f7478d27e6bcdb60c27197370e0",
        "documentation.pdf":"0ccc3228e401b9efe9dd1d14ec646966e989b6f408429b36644f236afffc173d"}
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
    for phrase in ("Last updated 11-4-2023","TL022 1","TL064 1","1N4148 14","B100K potentiometer 4","The switches on the CV1 and CV2 jacks should be wired to ground","Increase the value of all 2.7K resistors to 3.3K resistors"):
        if phrase not in s:raise ValueError("Original source text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=6:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC107_original_dual_comparator_and_logic_source_review_only",
            "source_sha256":HASHES,"date":"2023-11-04","author_pdf":results,"pages":6,
            "schematic_dual_label":"TL062P","BOM_dual_label":"TL022","schematic_quad_label":"TL064P","BOM_quad_label":"TL064",
            "actual_dual_device_unknown":True,"BOM_diode":"1N4148","BOM_diode_count":14,
            "logic_outputs":["BOTH","1ONLY","2ONLY","NONE"],"threshold_cv_jack_normals":"ground per p3/p5",
            "12V_gate_series_ohm":2700,"15V_author_gate_series_ohm":3300,
            "15V_author_optional_threshold_feed_ohm":[120000,150000],
            "actual_jack_numbered_contacts_qualified":False,"actual_gate_voltage_timing_and_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
