"""Visual artwork labels diverge from schematic numbered wirepad designators."""
import argparse
import json
import sys
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc112_intake import pinned
from scripts.check_bmc112_signal_roles import HEADER
def measure(directory):
    d=pinned(directory)
    s=" ".join(subprocess.check_output(["pdftotext","-f","5","-l","6","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("top PCB","panel PCB","Male Pin Headers","Female Pin Header","grounding wirepad"):
        if phrase not in s:raise ValueError("Original board assembly text differs")
    # Manually verified upper/lower p5 untraced renderings, not inferred traces.
    top=set(range(1,17));panel=set(range(1,17));schematic={int(x)for x in HEADER}
    return {"scope":"BMC112_visual_board_header_label_identity_not_copper_or_pin_mapping",
        "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"source_page":5,
        "top_board_visible_label_rows":[list(range(1,9)),list(range(9,17))],
        "panel_board_visible_label_rows":[list(range(9,17)),list(range(1,9))],
        "schematic_wirepad_labels":sorted(schematic),"board_only_labels":sorted(top-schematic),
        "schematic_only_labels":sorted(schematic-top),"common_label_count":len(top&schematic),
        "all_sixteen_labels_equal":top==schematic==panel,
        "actual_mapping_qualified":False,"physical_continuity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
