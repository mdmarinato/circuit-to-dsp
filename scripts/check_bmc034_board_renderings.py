"""Visible board-rendering population and author repair warning, not PCB continuity."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc034_intake import pinned
TOP=(100000,180000,100000,100000,20000,470000,1000,1000,470000,1000,10000,1000,10000,10000,100000,1000,10000)
BOTTOM=(1000,2200,470,47000,470000,1000,1000,470000,20000,1000,2200,1000,10000,10000,100000,1000,2200)
FOOTPRINTS={"LF347":14,"DG202CJN":16,"TL072P":8,"TL074P":14}
BOM={10:2,470:1,1000:11,2200:3,10000:6,20000:2,47000:1,100000:5,180000:1,470000:4}
def measure(directory):
    d=pinned(directory)
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation2.pdf"),"-"],text=True).split())
    if '93mm x 47mm' not in text or 'renderings of the PCB with and without traces' not in text:raise ValueError("Board document differs")
    pop=dict(Counter((*TOP,*BOTTOM,10,10)))
    if pop!=BOM:raise ValueError("Visible resistor population does not match revision 1.1 BOM")
    return {"scope":"BMC034_board_rendering_population_and_warning_not_copper_netlist",
            "source_sha256":{n:sha256(d[n]).hexdigest()for n in ("documentation1.pdf","documentation2.pdf")},
            "version1_1_board_mm":[93,47],"version1_1_render_page":6,"version1_board_page":6,
            "version1_1_footprints":FOOTPRINTS,"version1_1_visible_resistor_top_row_left_to_right":TOP,
            "version1_1_visible_resistor_bottom_row_left_to_right":BOTTOM,"version1_1_supply_resistors_ohm":[10,10],
            "version1_1_visible_resistor_population":pop,"version1_1_BOM_resistor_population":BOM,
            "version1_pot_rendering":{"FREQ":"A100K","FMOD":"B100K","RES1":"B100K","RES2":"B100K"},
            "version1_1_pot_rendering":{"FREQ":"A100K","FMOD":"A100K","RES1":"B100K","RES2":"B100K"},
            "version1_1_BOM_pot_counts":{"A100K":1,"B100K":3},
            "version1_1_visible_wirepads":["CV","CS","CT","IN1","IN2","LP1","LP2","0V","BP1","BP2","HP1","HP2"],
            "version1_linked_author_ground_warning_overlay":"negative_rail_bulk_positive_pad_to_FMOD_left_rendered_pad",
            "actual_ground_jumper_population":None,"actual_fitted_tapers":None,
            "actual_copper_pin_mapping_and_continuity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
