"""BMC053 two author revisions retained separately; no cross-revision reconstruction."""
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
HASHES={"index.html":"38823ad10370dfc055c88fba9022b2294f7e7ead4f743025f6296ebc2adbc1d1",
        "documentation.pdf":"456ebed43ffb74211bf8ffa02c0e6f97fa3b166b56ca06dd6e66e9f270b9e5d3",
        "documentation2.pdf":"5498e9e989ef2c20588f74b43efb39aae41dd4d5db4396012a34b6c5baa16807"}
PREVIOUS_LINK="https://www.bartonmusicalcircuits.com/4qmp/documentation.pdf"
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
    one,two=(" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/n),"-"],text=True).split())for n in ("documentation.pdf","documentation2.pdf"))
    for phrase in ("8-27-2017","16pin DIP package","10 ohm 6","4.7K ohm 2","100K ohm 21"):
        if phrase not in one:raise ValueError("Revision one text differs: "+phrase)
    for phrase in ("REVISION 2","February 26 2022","16pin SMT package","470 ohm 4","100K ohm 23","10 ohm 2",
                   "Replaced DIP package 13700 with SMD","Resistor value changes to increase input impedance","7805L","100K Cermet trimmer 5"):
        if phrase not in two:raise ValueError("Revision two text differs: "+phrase)
    with fitz.open(stream=d["documentation2.pdf"],filetype="pdf")as doc:
        if len(doc)!=5 or PREVIOUS_LINK not in [q.get("uri")for q in doc[0].get_links()]:raise ValueError("Original revision link differs")
    results={}
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            for name in ("documentation.pdf","documentation2.pdf"):
                results[name]={route:call(server.server_address,route,d[name],"application/pdf")
                               for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if any(r["/circuit-graph"]["http"]!=422 or r["/convert"]["http"]!=422 for r in results.values()):raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC053_original_rev1_DIP_and_rev2_SMT_separate_source_review",
            "source_sha256":HASHES,"revision1_date":"2017-08-27","revision2_date":"2022-02-26","rev2_previous_document_link":PREVIOUS_LINK,
            "author_pdf":results,"revision1_visible_OTA_input_network":{"audio_feed_ohm":4700,"shunt_each_ohm":10,"rejection_feed_ohm":100000},
            "revision2_visible_OTA_input_network":{"audio_feed_ohm":100000,"shunt_each_ohm":470,"rejection_feed_ohm":100000},
            "revision1_BOM_package":"16pin DIP","revision2_BOM_package":"16pin SMT",
            "revision2_visible_OTA_symbol":"NJM13700N","rev2_actual_manufacturer_and_full_orderable_qualified":False,
            "bypass_population_discrepancy":{"rev1_drawing":8,"rev1_BOM":6,"rev2_drawing":8,"rev2_BOM":6,"actual_fitted":None},
            "input_coupling_0_1uF_bypass_wirepad_pairs":[["AA","AB"],["MA","MB"]],"output_wirepads":["+O","-O","4O"],
            "offset_normal_5V_author_wiring":True,"actual_OTA_and_board_connections_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
