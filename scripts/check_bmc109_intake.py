"""Original dual voltage-controlled distortion and omitted BOM transistor population."""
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
HASHES={"index.html":"33651f5c659ce5882e91ba8d65896bc1d327845fadcdbc554e51e35337651616",
        "documentation.pdf":"67d142679a7cea2cc54e16daa275b29fa3afa583bef3ee7a86a4a52ec78c283c"}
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
    for phrase in ("BMC109. VC Distortion","both sections are identical","2N3904 transistor","sets the gain at 2.2","Red 3MM LED 4","TL074 1","TL072 1"):
        if phrase not in s:raise ValueError("Original source text differs: "+phrase)
    bom=s.split("A.PARTS LIST",1)[1].split("B. THE BOARD",1)[0]
    if "2N3904" in bom:raise ValueError("BOM transistor omission changed")
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=5:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC109_original_dual_voltage_controlled_distortion_source_review",
            "source_sha256":HASHES,"pages":5,"author_pdf":results,"schematic_transistor_label":"2N3904",
            "visible_transistor_count":4,"BOM_transistor_count":None,
            "schematic_noninverting_feedback_ohm":220000,"schematic_noninverting_ground_ohm":100000,
            "author_prose_output_gain":2.2,"literal_ideal_noninverting_gain":3.2,
            "actual_fitted_transistors_and_LED_orderables_qualified":False,
            "actual_balance_trim_calibration_and_transfer_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
