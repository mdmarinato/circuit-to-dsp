"""Exact legacy TO-92 regulator candidate against source roles and bypass population."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="be0f52138ef67c846647e20e31ab86f81eb93cc7fd835bbdb1ce4d70fc5bfaa0"
def measure(pdf):
    if pdf.is_symlink()or not pdf.is_file()or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate source differs")
    t=" ".join(subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split())
    for phrase in ("SNVS754O","TO-92 (legacy chip only)","GND 2, 3, 6, 7 2 2","VIN 8 3 3","VOUT 1 1 1",
                   "LM78L05ACZ/NOPB Active Production TO-92 (LP) | 3","VIN = 10V, CIN = 0.33µF, COUT = 0.1µF and IO = 40mA",
                   "TJ = 25°C 4.8 5 5.2","Legacy chip 4.75 5.25","Recommended load capacitor of 0.1µF or greater"):
        if phrase not in t:raise ValueError("Candidate condition differs: "+phrase)
    r=json.loads((ROOT/"database/source-revision-audits/bmc072-visible-roles-1144.json").read_text())
    if r["regulator_visible_roles"]!={"1":"v5","2":"gnd","3":"vp"}:raise ValueError("Source role differs")
    return {"scope":"BMC072_TI_LM78L05_legacy_TO92_candidate_pin_supply_and_threshold_bounds",
            "candidate_datasheet_sha256":SHA,"candidate_revision":"SNVS754O","candidate_orderable":"LM78L05ACZ/NOPB",
            "candidate_pin_roles":{"1":"VOUT","2":"GND","3":"VIN"},"source_visible_roles":r["regulator_visible_roles"],
            "source_drawing_label":"7805L","source_BOM_label":"7805 TO-92",
            "candidate_25c_output_v_10v_40mA":[4.8,5.2],"candidate_full_range_output_v_7to20v_1to40mA":[4.75,5.25],
            "candidate_test_caps_f":{"input":.33e-6,"output":.1e-6},"source_input_bulk_f":1e-5,
            "source_output_totals_f":{"drawn":1e-5+2e-8,"BOM":1e-5+2e-7},
            "conditional_ideal_drawn_threshold_v_if_candidate_bounds_held":[4.75/101,5.25/101],
            "actual_regulator_current_headroom_ESR_load_placement_and_fitted_part_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
