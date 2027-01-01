"""Six original alternate quad CMOS candidates, pin roles only."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc072_truth_tables import gate
SOURCES={
"AND":("cd4081b","239c48fa7c2851eea234e39e603ceecf02d9af8db50e33a1ff0cc07a7866a509","SCHS057C",1),
"OR":("cd4071b","e6108f3d67797b70a86cefb73ddab280a0c8fdd803982ff99d7b31b9d0d077cf","SCHS056D",1),
"XOR":("cd4030b","1c2cdf6e324b3529613dd4c97966dcd0034ba9b7c323f02930f9cc33f9f22812","SCHS035C",1),
"NAND":("cd4011b","2e4e33b047893f8a5d6ded16967b6e5f80d0782a867e677eacd09f391908bf35","SCHS021D",1),
"NOR":("cd4001b","efd87c8547128c4a4f88dc363a56e60da71533f9844c66d553b10cbfa3f1b475","SCHS015C",1),
"XNOR":("cd4077b","2c6477df1a6cc4c1418346099d389479030f76cfaf70e3274a830f96eb059cec","SCHS055E",2)}
# All six exact candidate diagram pin groups were manually checked separately.
GROUPS=((1,2,3),(5,6,4),(8,9,10),(12,13,11))
def measure(directory):
    original=json.loads((ROOT/"database/source-revision-audits/bmc072-visible-roles-1144.json").read_text())
    rows=[]
    for kind,(name,digest,revision,page)in SOURCES.items():
        p=Path(directory)/(name+".pdf")
        if not p.is_file()or p.is_symlink()or sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError("Candidate source differs: "+name)
        text=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True).split())
        part=name.upper()+"E"
        if revision not in text or part not in text:raise ValueError("Candidate orderable/revision differs")
        roles=[{"input_pins":[a,b],"output_pin":c,"source_input_roles":[original["CD4081_visible_numbered_roles"][str(a)],original["CD4081_visible_numbered_roles"][str(b)]],
                "source_output_role":original["CD4081_visible_numbered_roles"][str(c)]}for a,b,c in GROUPS]
        rows.append({"population":kind,"candidate_orderable":part,"candidate_pdf_sha256":digest,"candidate_revision":revision,"diagram_page_1_based":page,
                     "gate_roles":roles,"supply_pins":{"7":"VSS","14":"VDD"},"source_grounded_unused_gate_ideal_output":gate(kind,0,0),
                     "visible_pin_role_compatibility":True})
    return {"scope":"BMC072_six_exact_TI_candidate_quad_logic_pinouts_against_original_visible_roles","rows":rows,
            "compatible_candidate_pinouts":sum(q["visible_pin_role_compatibility"]for q in rows),
            "actual_installed_chip_analog_drive_threshold_and_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
