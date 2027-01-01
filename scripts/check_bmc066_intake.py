"""Original BMC066 dual triple-buffer source and explicit BOM discrepancies."""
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
HASHES={"index.html":"f5602a207849399df71fa50e1bd909bd480b2c30a9cbda328392aba214ff230a",
        "documentation.pdf":"d3035847b55acb6aaf9ccc078229639e6293837de5495b2ef3e3be9517b34135"}
def pinned(directory):
    files={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Original source missing")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Pinned original differs")
        files[n]=raw
    return files
def measure(directory):
    d=pinned(directory);flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC066. 4HP 2X3 Buffer","second channel's input is normalized","all six outputs",
                   "TL072 1","10 ohms 2","1K 6","100K 2",".1uf 2","10uf 2","8 pin DIP socket 2","Jacks 8","PJ-323M",
                   "additional .01uf capacitors","does not show connections to ground"):
        if phrase not in flat:raise ValueError("Original source text differs: "+phrase)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:response={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                      for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if response["/circuit-graph"]["http"]!=422 or response["/convert"]["http"]!=422:raise ValueError("Unqualified image accepted")
    return {"scope":"BMC066_original_dual_triple_buffer_raw_input_normalization",
            "source_sha256":HASHES,"schematic_page":2,"bom_page":3,"board_drawing_page":4,"author_pdf":response,
            "visible_channel_input_shunt_ohm_each":100000,"visible_output_series_ohm_each":1000,
            "visible_three_outputs_each":["OUT1A","OUT1B","OUT1C","OUT2A","OUT2B","OUT2C"],
            "normal_route":"IN1 tip to IN2 switch, bypassed by external IN2 plug",
            "visible_TL072_pin_roles":{"1":"Buffer1","2":"Buffer1","3":"IN1","4":"negative rail","5":"IN2","6":"Buffer2","7":"Buffer2","8":"positive rail"},
            "author_PJ323M_jacks":8,"power_bypass_discrepancy":{"drawing_and_prose_f":1e-8,"BOM_f":1e-7,"actual_fitted":None},
            "BOM_TL072_count":1,"BOM_DIP_socket_count":2,"actual_socket_population_known":False,
            "author_board_trace_image_omits_ground_connections":True,"native_pin_graph_and_actual_PCB_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
