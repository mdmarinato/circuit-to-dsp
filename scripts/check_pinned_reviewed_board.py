"""Actual exact opt-in board metadata comparison; no clearance/copper waiver."""
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_pcb_pair import compare_schematic_pcb,compare_pinned_reviewed_schematic_pcb
from scripts.check_len_switches_intake import pinned as sp,export_xml as sx
from scripts.check_len_filter2_intake import pinned as fp,export_xml as fx
def attempt(name,directory,pin,export):
    files=pin(directory);xml,diag=export(files)
    if diag:raise ValueError("Unexpected CAD diagnostic.")
    board=files[name+".kicad_pcb"]
    try:compare_schematic_pcb(xml,board)
    except ValueError as e:old=str(e)
    else:raise ValueError("Default strict board refusal changed.")
    try:report={"status":"observed","result":compare_pinned_reviewed_schematic_pcb(xml,board)}
    except ValueError as e:report={"status":"refused","reason":str(e)}
    try:compare_pinned_reviewed_schematic_pcb(xml,board+b"\n")
    except ValueError as e:mutation={"refused":True,"reason":str(e)}
    else:raise ValueError("Changed board unexpectedly allowed.")
    return {"source":name,"default_refusal":old,"opt_in":report,"changed_board_control":mutation}
def measure(s,f):
    return {"scope":"exact_opt_in_board_pad_metadata_diagnostic_only","rows":[attempt("Switches",s,sp,sx),attempt("Filter2",f,fp,fx)],
        "default_gate_changed":False,"source_certified":False,"copper_continuity_verified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--switches",type=Path,required=True);p.add_argument("--filter2",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.switches,a.filter2),indent=2,allow_nan=False))
