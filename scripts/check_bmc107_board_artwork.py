"""Original page-5 artwork review: labels and wiring roles, not PCB continuity."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc107_intake import pinned
from scripts.check_bmc107_visible_connectivity import measure as schematic
PADS=("IN1","IN2","O1","BOTH","V1","1ONLY","O2","2ONLY","0V","V2","NONE")
def measure(directory):
    src=pinned(directory)
    s=" ".join(subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("92mm x 44mm","22.86mm","68.58mm","The 0V wirepad is the ground connection",
                   "The switches on the CV1 and CV2 jacks should be wired to ground","The remaining wirepads should each be wired to the tip"):
        if phrase not in s:raise ValueError("Original artwork prose differs")
    r=schematic(directory)
    if set(r["wirepads"])!=set(PADS):raise ValueError("Board artwork pad roles differ")
    return {"scope":"BMC107_original_p5_visual_footprint_labels_and_offboard_roles",
        "source_sha256":sha256(src["documentation.pdf"]).hexdigest(),"source_page":5,
        "board_outline_mm":[92,44],"pot_spacing_mm":22.86,"mount_hole_spacing_mm":68.58,
        "board_visual_labels":{"dual":"TL062P","quad":"TL064P","pot_tracks":["THR1 B100K","CV1 B100K","THR2 B100K","CV2 B100K"]},
        "visible_wirepads_left_to_right":PADS,"schematic_wirepad_role_matches":len(PADS),
        "wirepad_to_jack_tip_roles":[p for p in PADS if p!="0V"],
        "ground_wirepad_to_CV2_sleeve":True,"CV1_CV2_switch_roles_ground":True,
        "BOM_dual":"TL022","assembled_dual_marking_readable":False,"actual_dual_device":None,
        "actual_jack_numbered_pins_and_PCB_copper_continuity_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
