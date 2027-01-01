"""Pinned source artwork corroboration, not fitted component measurement."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc071_intake import pinned
def measure(directory):
    d=pinned(directory)
    s=" ".join(subprocess.check_output(["pdftotext","-f","4","-l","4","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("PCB is 84mm x 36mm","jacks are spaced 14mm apart","does not show connections to ground"):
        if phrase not in s:raise ValueError("Source artwork statement differs: "+phrase)
    # Manually read labels from exact pinned artwork p4.
    labels={"1OFF_coupling":".01","1ON_coupling":".01","2OFF_coupling":".01","2ON_coupling":".01",
            "left_IC_adjacent":".01","center_IC_adjacent":".01","right_IC_adjacent":".01"}
    return {"scope":"BMC071_original_board_artwork_corroborates_schematic_ceramic_labels",
            "source_pdf_sha256":sha256(d["documentation.pdf"]).hexdigest(),"artwork_page_1_based":4,
            "author_PCB_mm":[84,36],"author_jack_spacing_mm":14,"visible_ceramic_artwork_labels":labels,
            "visible_IC_labels":["TL074P","4001N"],"jack_artwork_left_to_right":["1OFF","1ON","1OUT","2OFF","2ON","2OUT"],
            "artwork_jack_pad_function_order_top_to_bottom":["W","T","S"],"source_BOM_ceramic_f":1e-7,
            "artwork_corroborates_schematic_not_BOM":True,"ground_plane_explicitly_omitted":True,
            "installed_value_readable_from_photo":False,"native_contact_numbering_and_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
