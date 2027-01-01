"""Original two independent resonant glide channels and untested modification boundary."""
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
HASHES={"index.html":"a98394e4c72d4ed03bceac960d2ebf5e930e6b73ca630a969326b632d335e894",
        "documentation.pdf":"5e4a86e70a374fdec1ae048315dac4b1bc83381589d8329916cfbeea8113c9c4"}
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
    for phrase in ("Last updated 11-17-2023","two channels are independent and identical","TL064 2","A500K Dual Gang 2","33K 2","1uf Film capacitor 4","All of these mods are untested.","At least two should be switching jacks"):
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
    return {"scope":"BMC106_original_dual_resonant_glide_source_review_only",
            "source_sha256":HASHES,"date":"2023-11-17","author_pdf":results,"pages":6,"channels":2,
            "drawn_SLEW_tracks_each":"A500K dual gang","drawn_RES_track":"A100K","author_RES_taper_alternative":"B100K",
            "pole_series_min_ohm":1000,"pole_cap_f":1e-6,"resonance_ground_series_ohm":33000,"resonance_gain_resistors_ohm":[10000,10000],
            "author_modifications_explicitly_untested":True,"input_output_wirepads":["I1","I2","O1","O2"],
            "actual_jack_switch_contacts_package_and_pot_tracking_qualified":False,
            "actual_max_resonance_saturation_and_oscillation_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
