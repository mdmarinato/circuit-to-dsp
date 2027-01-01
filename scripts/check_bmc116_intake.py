"""Original BMC116 source identity and strict raster refusal."""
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
HASHES={"index.html":"1bb11e3ac680c99cbee382327ac4ee8690aff98dd8798ae336b3adf14e7770a2",
        "documentation.pdf":"ad7c557cb132b2592ebfdc40edf8a40423855519c15faaa37f8ed6669484bbcb"}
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
    for phrase in ("BMC116. VC Burst Generator","2.5hz to 25hz","1 to 16","65ms to 1s","12F683 microcontroller","~11V to ~5V","12F683 1 Should have come with your PCB"):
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
    return {"scope":"BMC116_original_PIC_burst_generator_analog_conditioning_and_firmware_boundary",
        "source_sha256":HASHES,"pages":5,"author_pdf":results,"microcontroller":"12F683",
        "author_frequency_range_hz":[2.5,25],"author_count_range":[1,16],"author_time_range_s":[.065,1.],
        "author_nominal_duty_cycle":.5,"source_gate_divider_ohm":[220000,100000],
        "ideal_no_drop_11v_gate_upper_bound_v":11*100000/320000,"author_gate_high_prose_v_approx":5.,
        "original_firmware_link_found_in_provided_source":False,"actual_firmware_timing_random_state_and_circuit_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
