"""Original PCB visible labels and wiring roles, without native net inference."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc115_intake import pinned
def measure(directory):
    raw=pinned(directory)
    text=" ".join(subprocess.check_output(["pdftotext","-f","5","-l","6","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("93mmx48mm","21mm apart","IN – tip of the Input jack","CV1 – tip of the cv input jack","RS – Tip of the resonance send jack","RR – Tip of the rsonance return jack","Out – Tip of the Output jack","0V – Ground, connect to the sleeve of any jack.","SA – Top lug of the inverter toggle","SB – Center lug of the inverter toggle","SC – Bottom lug of the inverter toggle"):
        if phrase not in text:raise ValueError("Source wiring text differs")
    return {"scope":"BMC115_page5_artwork_and_page6_wiring_roles",
      "source_pdf_sha256":sha256(raw["documentation.pdf"]).hexdigest(),"board_dimensions_mm":[93,48],"pot_pitch_mm":21,
      "board_visible_pot_labels":{"IN_LEV":"A100K","CUTOFF":"B100K","FCV":"B100K","IRES":"A100K","XRES":"A100K"},
      "bom_pot_types":{"A100K":2,"B100K":3},
      "board_visible_component_labels":{"input_feed_ohm":120000,"missing_bias_return_ohm":2200,"missing_feedback_cap_f":1e-10,"internal_floor_resistor_ohm":220},
      "board_visible_opamp_label":"TL084P","bom_opamp_generic":"TL084",
      "wirepad_roles":{"IN":"input_tip","0V":"sleeve_ground","CV1":"cutoff_cv_tip","RS":"resonance_send_tip","RR":"resonance_return_tip","OUT":"output_tip","SA":"toggle_top","SB":"toggle_center","SC":"toggle_bottom"},
      "actual_schematic_to_PCB_native_connectivity_qualified":False,"fitted_pot_taper_and_installed_values_qualified":False,
      "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
