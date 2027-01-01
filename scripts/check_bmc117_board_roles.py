"""Pinned PCB artwork roles with omitted ground plane and unknown contact map."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc117_intake import pinned
def measure(directory):
    d=pinned(directory)
    s=" ".join(subprocess.check_output(["pdftotext","-f","4","-l","4","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("ground plane isn’t shown","PCB is 62mm x40mm","pots are spaced 25.4mm apart",
                   "GD – Ground wirepad","1V – 1 Volt/Octave input","CV – Connect to the tip of CV input jack","O – Output"):
        if phrase not in s:raise ValueError("Source board statement differs: "+phrase)
    return {"scope":"BMC117_pinned_author_PCB_artwork_labels_and_wiring_boundary",
            "source_pdf_sha256":sha256(d["documentation.pdf"]).hexdigest(),"page_1_based":4,
            "board_extent_author_mm":[62,40],"author_pot_spacing_mm":25.4,"author_mount_spacing_mm":25.4,
            "visible_board_device_labels":["12F683","TL074P","7805L","20mhz"],
            "visible_board_control_labels":["TUNE 25K","COARSE B100K","FINE B100K","FCV A100K"],
            "visible_named_pads_top_to_bottom":["GD","O","CV","1V"],
            "author_wiring_roles":{"GD":"ground jack sleeves per panel material","O":"output tip","CV":"CV input tip","1V":"one volt/octave input tip"},
            "schematic_regulator_label":"7805L","bom_regulator_label":"7805 TO-92",
            "ground_plane_explicitly_omitted":True,"native_numbered_connector_mapping_verified":False,
            "physical_board_continuity_verified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
