"""Original divided step sequencer with shared eight-pot bank."""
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
HASHES={"index.html":"8a555541d427f229c3a5d2ee75fd909a4b7eef41611a66bec84a42627df1f4af",
        "documentation.pdf":"96c0feda61dd23fc763451759306d25cfa8931c0c987ff841ee09f9f6abf6bbe"}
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
    for phrase in ("BMC112. Divided Step Sequencer","fine mode it goes from 0V to +2.6V","+5V or +2.7V","CD4051 4","CD4024 1","B100K 9mm PC Mount 8","64 to reset"):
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
    return {"scope":"BMC112_original_shared_eight_step_voltage_bank_four_divided_outputs",
        "source_sha256":HASHES,"pages":6,"author_pdf":results,"counter":"CD4024","analog_muxes":["CD4051"]*4,
        "divisors":[1,2,4,8],"shared_step_count":8,"author_fine_range_p2_v":2.6,"author_fine_range_p3_v":2.7,
        "drawn_fine_feed_ohm":10000,"drawn_pot_track_ohm":100000,"unloaded_track_nominal_fine_v":5*(100000/8)/(10000+100000/8),
        "actual_reset_clock_timing_and_analog_switches_qualified":False,
        "physical_pcb_and_jack_contacts_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
