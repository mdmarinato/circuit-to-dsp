"""Original BMC32 blended bandpass source with exact blend feedback value."""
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
HASHES={"index.html":"32f2b49fe12f86926a72b46ce96bbd38eb41a7198735af97dceb2fd461bebcf7",
        "documentation.pdf":"fdc9c718e8cf29f1a2aed0fd0cc1a105400e9670396b71294061a4aae77c589c"}
def pinned(directory):
    result={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Original source differs")
        result[n]=raw
    return result
def measure(directory):
    d=pinned(directory);flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for needle in ("BMC32. Blended Bandpass","Written May 11th, 2015","gain of 2","220K 1","100K 8","TL074 1","TL072 1",
                   "470 ohm 2","4.7K 1",".02uf 2","Dual Gang","SPDT On-On 1","by half"):
        if needle not in flat:raise ValueError("Original document text differs: "+needle)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:result={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:raise ValueError("Unverified image source accepted")
    return {"scope":"BMC032_original_visible_blended_bandpass_schematic",
            "source_sha256":HASHES,"document_literal_title":"BMC32. Blended Bandpass","document_literal_date":"May 11th, 2015",
            "schematic_page":3,"bom_page":4,"author_pdf":result,"visible_integrator_cap_f":[20e-9,20e-9],
            "visible_integrator_fixed_series_ohm":[470,470],"visible_frequency_control":"B100K dual gang",
            "visible_resonance_control":"B100K","visible_resonance_fixed_ohm":[1000,4700],
            "visible_blend_control":"A100K","visible_blend_feedback_ohm":220000,"visible_blend_input_resistors_ohm":[100000,100000],
            "prose_nominal_output_gain":2,"drawing_unloaded_virtual_ground_inverting_gain_term":2.2,
            "author_SPDT_inversion_switch":True,"visible_power_filter_resistors_ohm":[10,10],
            "visible_power_cap_f":[10e-6,10e-6],"native_pin_graph_or_actual_rails_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
