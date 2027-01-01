"""Pin the original MultiPWM schematic and source discrepancies."""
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
HASHES={"index.html":"1fe230694e168e760d9aad392056bf258d42e64806509b29f16248abb74daf78",
        "documentation.pdf":"9b72698448b45d55158cb16d1f81562c49e402799751053077061bff5e5db49a"}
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
    original=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("bank of seven op-amps wired as comparators","TL074 3 14 pin DIP package","47K 3 Replace with 62Kohm if using a +/-15V system","100K 13","750K 7","Unmarked capacitors are .01uf",".1uf 6 cheap ceramic disc.","The PCB is 75mm x 50mm"):
        if phrase not in original:raise ValueError("Original text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=6:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC059_original_MultiPWM_source_review_only",
            "source_sha256":HASHES,"pages":6,"author_pdf":results,"output_wirepads":["3MX","5MX","8MX"],
            "comparator_counts_by_output":{"3MX":2,"5MX":4,"8MX":7},
            "output_feedback_ohm":{"drawing_12V":47000,"author_BOM_15V_alternative":62000},
            "bypass_discrepancy":{"schematic_prose_f":1e-8,"BOM_f":1e-7,"visible_count":6,"actual_fitted_f":None},
            "threshold_ladder_endpoint_tap":{"drawing":"before_outer_1k_comparator_feeds","prose":"ambiguous_after_feeds","actual":None},
            "actual_comparator_switching_and_package_mapping_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
