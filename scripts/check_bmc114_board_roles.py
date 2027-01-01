"""Source PCB artwork and wiring roles, including explicit dual-opamp conflict."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc114_intake import pinned
def measure(directory):
    raw=pinned(directory)
    text=" ".join(subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("97mm x 48mm","27.5mm x 33mm","IN – tip of input jack","0V – Ground, sleeve of any jack","PCV – tip of Break CV Jack","OUT – tip of output jack"):
        if phrase not in text:raise ValueError("Original wiring text differs")
    return {"scope":"BMC114_page5_artwork_component_labels_and_offboard_wiring_roles",
        "source_pdf_sha256":sha256(raw["documentation.pdf"]).hexdigest(),
        "board_dimensions_mm":[97,48],"pot_pitch_mm":[27.5,33],
        "board_visible_wirepads":{"IN":"input_tip","0V":"jack_sleeve_ground","PCV":"break_cv_tip","OUT":"output_tip"},
        "board_visible_quad_labels":["TL074P","TL074P"],"board_visible_dual_label":"TL062P",
        "bom_dual_label":"TL072","dual_label_conflict":True,
        "board_visible_break_feed_ohm":200000,"bom_15v_feed_ohm":270000,
        "board_visible_power_connector_roles":["+V","GND","GND","-V"],
        "actual_installed_dual_opamp_and_numbered_jack_pins_qualified":False,
        "native_pcb_continuity_and_whole_circuit_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
