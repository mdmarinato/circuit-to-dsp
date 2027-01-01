"""Exact BMC049 rev2 source review retaining contradictory channel and polarity prose."""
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

HASHES={"index.html":"f9b561201dfab3330babf5549c3060e11b7432bc2b4eb40196ef889df2e3c6d4",
        "documentation.pdf":"83b58b01a1e060207a470a5862354875cc023da87c340ef60bb77058fcf88e4d"}


def pinned(directory):
    result={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():
            raise ValueError("Missing exact original source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Original source differs")
        result[name]=raw
    return result


def measure(directory):
    f=pinned(directory)
    t=subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True,timeout=30)
    flat=" ".join(t.split())
    for phrase in ("Rev 2 is a five channel mixer","The attenuverter cell is repeated four times",
                   "expand the mixer to eight channels","then another to uninvert the signal",
                   "10 channel mixer","B100K","Last updated 4-17-2023"):
        if phrase not in flat:
            raise ValueError("Original revision evidence differs")
    with HTTPServer(("127.0.0.1",0),Quiet) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            result={route:call(server.server_address,route,f["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:
            server.shutdown();worker.join()
    if result["/convert"]["http"]==200:
        raise ValueError("Unqualified original unexpectedly converted")
    return {"scope":"original_BMC049_rev2_visual_signal_structure_and_conflicting_prose",
            "source_sha256":HASHES,"author_doc_revision":"2023-04-17","author_pdf":result,
            "schematic_page":2,"schematic_visible_channels":5,"revision_text_channels":5,
            "older_description_channels":4,"older_expansion_text_channels":8,"revision_expansion_channels":10,
            "visible_stage_roles":[{"input":i,"device":d,"pins_inverting_noninverting_output":pins}
              for i,d,pins in [(1,"TL074P",[2,3,1]),(2,"TL074P",[6,5,7]),(3,"TL074P",[9,10,8]),
                               (4,"TL074P",[13,12,14]),(5,"TL072P",[6,5,7])]],
            "visible_nominal_cell":{"pot_ohm":100000,"pot_label":"B100K","input_ohm":200000,
                                    "feedback_ohm":200000,"bus_feed_ohm":100000},
            "visible_summer":{"device":"TL072P","pins_inverting_noninverting_output":[2,3,1],
                              "feedback_ohm":100000,"series_out_ohm":1000,"visible_post_cell_inversions":1},
            "prose_post_cell_inversions":2,"source_polarity_and_revision_conflict":True,
            "physical_knob_polarity_and_MX_expansion_qualified":False,
            "native_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
