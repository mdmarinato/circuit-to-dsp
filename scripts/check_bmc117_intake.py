"""Pinned original Simple Square VCO identity, preserving the cover discrepancy."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call
HASHES={"index.html":"523ace713f620062c8f7f86cfd104359c6876507d1c2ea113818c6d0f98078c0",
        "documentation.pdf":"4785983110502580975dae81d227dcbcf33a0846fdd031c1aade5fb5d32fdb74"}
def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink() or not p.is_file():raise ValueError("Missing original source: "+n)
        b=p.read_bytes()
        if sha256(b).hexdigest()!=d:raise ValueError("Different source: "+n)
        out[n]=b
    return out
def measure(directory):
    import fitz
    d=pinned(directory)
    page=d["index.html"]
    if b"BMC117 Simple Square VCO" not in page or b'PCB/PIC set' not in page:
        raise ValueError("Author project identity differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC116 Simple Square VCO","18hz (D0) to 3770hz (A#7)","12F683 microcontroller","20mhz crystal oscillator","150K and 175K","120K/100K resistor"):
        if phrase not in s:raise ValueError("Original source differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=5:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf") for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC117_original_Simple_Square_VCO_source_and_missing_firmware","source_sha256":HASHES,"pages":5,
            "author_project_number":"BMC117","pdf_cover_number":"BMC116","cover_label_conflict":True,"author_pdf":results,
            "microcontroller":"PIC12F683","external_crystal_hz":20000000,"author_pitch_range_hz":[18,3770],
            "source_pitch_trim_ohm":[150000,175000],"source_output_divider_ohm":[120000,100000],
            "forced_12v_unloaded_divider_v":12*100000/220000,"original_program_link_found":False,
            "author_page_mentions_PCB_PIC_set":True,"actual_firmware_and_physical_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
