"""Source-backed envelope follower schematic and explicit document discrepancies."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call

HASHES={"index.html":"67c8c28bfa9f5b5440365edb5a6717541d25f2cf9563a67b9bda3d3772226824",
        "Documentation.pdf":"c9b83b87ff7e039e5f75731c854d1ef68e7df72aaa130461f5efcfbe30297c60"}


def pinned(directory):
    result={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact author source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Original source differs")
        result[name]=raw
    return result


def measure(directory):
    f=pinned(directory)
    text=subprocess.check_output(["pdftotext","-layout",str(directory/"Documentation.pdf"),"-"],text=True,timeout=30)
    flat=" ".join(text.split())
    for phrase in ("BMC 075. Envelope Follower","A 470pf capacitor","100pf 1",
                   "CD4066","drops below -.275V","rises above -.025V","threshold of +.12V",
                   "GO → The tip of the ground jack"):
        if phrase not in flat:raise ValueError("Exact author evidence differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:result={route:call(server.server_address,route,f["Documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();worker.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:
        raise ValueError("Unqualified source unexpectedly accepted")
    return {"scope":"BMC075_original_visible_envelope_hold_timing_and_document_conflicts",
            "source_sha256":HASHES,"schematic_page":3,"bom_page":5,"wiring_page":6,
            "author_pdf":result,"visible_input_cap_f":.1e-6,"visible_input_pot":"A100K",
            "visible_input_feedback_ohm":470000,"visible_feedback_cap_f":100e-12,
            "bom_feedback_cap_f":100e-12,"prose_feedback_cap_f":470e-12,
            "feedback_cap_document_conflict":True,"actual_fitted_feedback_cap_f":None,
            "visible_threshold_negative_divider_ohm":[470000,10000,1000],
            "visible_threshold_positive_divider_ohm":[100000,1000],
            "author_prose_thresholds_v":[-.275,-.025,.12],
            "visible_switch_roles":[{"role":"transfer","signal_pins":[8,9],"control":6},
                                    {"role":"reset","signal_pins":[1,2],"control":13},
                                    {"role":"discharge_first","signal_pins":[4,3],"control":5},
                                    {"role":"discharge_second","signal_pins":[11,10],"control":12}],
            "visible_CD4066_supply":{"VDD14":"+12V","VSS7":"0V"},
            "visible_hold_capacitors_f":[.1e-6,.1e-6],"visible_reset_pulse_cap_f":.1e-6,
            "visible_reset_pulse_shunt_ohm":10000,"visible_smooth_pot":"A500K",
            "visible_gate_pot":"B100K","visible_gate_divider_ohm":[2700,2200],
            "gate_output_label":"GO","wiring_prose_ground_jack_conflict":True,
            "native_pin_net_export_qualified":False,"actual_switch_timing_and_gate_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
