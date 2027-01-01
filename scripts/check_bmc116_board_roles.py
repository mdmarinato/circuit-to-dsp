"""Visual source artwork and wiring; retain dual family discrepancy."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc116_intake import pinned
def measure(directory):
    raw=pinned(directory)
    text=" ".join(subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("70mm x 44mm","18mm apart","GD – ground, wire to the sleeve","RT – Wire to the center lug of the random toggle","MT – Wire to the center lug of the mode toggle","IN – Wire to the tip of the gate input jack"):
        if phrase not in text:raise ValueError("Source wiring differs")
    return {"scope":"BMC116_page5_artwork_and_wiring_source_discrepancy",
        "source_pdf_sha256":sha256(raw["documentation.pdf"]).hexdigest(),"board_dimensions_mm":[70,44],"pot_pitch_mm":18,
        "board_visible_mcu":"12F683","board_visible_quad_label":"TL064P","bom_quad_label":"TL074",
        "board_visible_regulator":"7805L","bom_regulator":"78L05",
        "board_visible_pad_labels":["OUT","IN","RCV","FCV","MT","RT","+5","GND"],
        "wiring_pad_labels":["OUT","IN","RCV","FCV","MT","RT","+5V","GD"],
        "board_visible_pot_labels":{"REPEATS":"B100K","R_MOD":"B100K","FREQ":"B100K","F_MOD":"B100K"},
        "source_quad_label_conflict":True,"actual_installed_quad_and_native_connectivity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
