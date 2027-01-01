"""Original two-input six-output voltage computation and absolute-value gain boundary."""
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
HASHES={"index.html":"37560824e74da5dbc057c3566cccd8eb2c3576884d6bc65bbaf0e51751147e9a",
        "documentation.pdf":"88d72adc42daee1225867775c836d626fc4f864b7812b4d542be535d11632b3b"}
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
    for phrase in ("BMC113. Voltage Compute","ABS DIF – Outputs the absolute difference","1N4148 6","TL074 2","TL072 1","200K 1","100mm x 39mm"):
        if phrase not in s:raise ValueError("Original source text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=4:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC113_original_two_input_six_output_voltage_computation_source_review",
            "source_sha256":HASHES,"pages":4,"author_pdf":results,
            "outputs":["LOW","HIGH","+SUM","-SUM","A-B","ABS_DIF"],
            "absolute_difference_drawn_direct_feed_ohm":200000,"absolute_difference_drawn_half_wave_feed_ohm":100000,
            "absolute_difference_drawn_feedback_ohm":100000,"absolute_difference_author_prose_gain":1,
            "literal_gain_requires_independent_check":True,"actual_jack_contacts_and_diode_states_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
