"""Pinned source BMC072 logic substitutions and inconsistent analog prose."""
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
HASHES={"index.html":"b350e6745cc6b969dd706b469c0958b1eb6e2e470c18e31f12cd118fd4a0220b",
        "documentation.pdf":"64cb38e9c2fde23f7fe3dd2eafe3b1e30681cd62f2460a4553377388295dee9d"}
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
    if b"BMC72 4In 3Out Logic Gates"not in d["index.html"]:raise ValueError("Author page differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC072. 4HP 4In-3Out Logic Gates","master logic gate output fed from the output of the other two gates",
                   "high input is any voltage over 0.12V","100K/1K voltage divider creating a voltage of 0.12V",
                   "An unused comparator's inputs are grounded","LM339 and CD4081 are both powered by the +5V supply",
                   ".1uf 2 cheap ceramic disc."):
        if phrase not in s:raise ValueError("Original source differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=5:raise ValueError("Unexpected source pages")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified source unexpectedly accepted")
    return {"scope":"BMC072_original_three_logic_outputs_six_documented_gate_populations_and_analog_conflicts",
            "source_sha256":HASHES,"pages":5,"author_pdf":results,
            "source_function_populations":{"AND":"CD4081","OR":"CD4071","XOR":"4030","NAND":"4011","NOR":"4001","XNOR":"4077"},
            "source_threshold_prose_v":.12,"visible_divider_supply_v":5.,"visible_divider_ohm":[100000,1000],
            "ideal_forced_5v_divider_v":5/101,"source_threshold_conflict":True,
            "drawn_ceramic_label_f":1e-8,"bom_ceramic_label_f":1e-7,"bom_ceramic_count":2,
            "author_prose_unused_comparator":"inputs grounded","drawn_four_comparators_used":True,"drawn_unused_logic_gate_inputs_grounded":True,
            "actual_installed_variant_LM339_common_mode_and_caps_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
