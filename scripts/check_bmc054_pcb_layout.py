"""BMC054 original board placement and offboard wiring review; no copper certainty."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_intake import pinned
from scripts.check_bmc054_visible_connectivity import PADS
FOOTPRINTS={"TL074P":2,"fixed_100k":18,"fixed_1k":4,"fixed_10ohm":4,"47u":4,"10u":2,
            "small_bypass":4,"LEV_A100K_three_pads":4,"PAN_B100K_six_pads":4,"HVOL_B100K_six_pads":1}
# Colored p4 placement marks retained only for documented alternate build.
PINK={"TL074P_output":1,"fixed_100k":2,"fixed_1k":4,"fixed_10ohm":2,"47u":4,"HVOL_B100K":1}
JACK_ROLES={**{f"IN{i}":"mono_tip"for i in range(1,5)},"LO":"mono_tip","RO":"mono_tip",
            "HL":"stereo_tip","HR":"stereo_ring","0V":"stereo_sleeve"}

def measure(directory):
    import fitz
    d=pinned(directory)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as pdf:
        if len(pdf)!=6 or len(pdf[3].get_image_info())!=1:raise ValueError("Original placement page differs")
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("98mm x 40mm","61mm apart","20.3mm apart","HL","HR","tip lug","ring lug","sleeve connector","pink","LBUSS","RBUSS"):
        if phrase not in flat:raise ValueError("Original placement prose differs: "+phrase)
    if set(JACK_ROLES)|{"LBUSS","RBUSS"}!=set(PADS):raise ValueError("Stock wirepad labels changed")
    return {"scope":"BMC054_original_PCB_placement_and_written_offboard_wiring_only",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"board_mm":[98,40],"mounting_hole_spacing_mm":61,
            "pot_spacing_mm":20.3,"placement_visual_counts":FOOTPRINTS,"visible_8_input_omission_marks":PINK,
            "blue_marks_same_two_1k_footprints_for_headphone_level_modification":2,
            "offboard_wirepad_written_roles":JACK_ROLES,"external_bus_wirepads":["LBUSS","RBUSS"],
            "visible_HVOL_footprint_pad_count":6,"visible_numbered_HVOL_contacts_or_copper_paths":False,
            "right_HVOL_physical_pin_assignment_qualified":False,"eight_input_variant_board_netlist_qualified":False,
            "native_PCB_continuity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
