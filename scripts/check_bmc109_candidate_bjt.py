"""Manufacturer candidate pin roles and documented gain-test boundary only."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc109_visible_connectivity import measure as visible
SHA="3f2d1f4e520101033c9264d6022120e222a04443f08cf42b34566a25784ed245"
PRIOR_SHA="f36a58f407af4329ae366042ab0cfa3725802b8dd77291eb02208b31b4f30adc"
def measure(directory,manufacturer):
    p=Path(manufacturer)
    if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=SHA:raise ValueError("Exact candidate manufacturer PDF required")
    def page(n):return " ".join(subprocess.check_output(["pdftotext","-f",str(n),"-l",str(n),"-layout",str(p),"-"],text=True,stderr=subprocess.PIPE).split())
    a=page(1);b=page(2)
    for phrase in ("1: Emitter","2: Base","3: Collector","CASE 135AN","CASE 135AR"):
        if phrase not in a:raise ValueError("Candidate pin table differs")
    for phrase in ("IC = 0.1 mA, VCE = 1.0 V 40","IC = 1.0 mA, VCE = 1.0 V 70","IC = 10 mA, VCE = 1.0 V 100 300"):
        if phrase not in b:raise ValueError("Candidate documented minimum gain rows differ")
    r=visible(directory);mapping={}
    for key,q in r["transistors"].items():
        if q["drawn_label"]!="2N3904":raise ValueError("Source transistor label differs")
        mapping[key]={"1":q["roles"]["emitter"],"2":q["roles"]["base"],"3":q["roles"]["collector"]}
    raw=(ROOT/"database/source-revision-audits/bmc109-tail-budget-1011.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Tail receipt differs")
    rows=json.loads(raw)["rows"]
    admitted=[q for q in rows if q["forward_tail_current_condition"]and not q["prior_rail_refusal"]]
    below=[q for q in admitted if q["expected_current_a"]<.0001]
    return {"scope":"BMC109_2N3904_onsemi_candidate_pin_and_gain_test_condition_not_fitted",
        "candidate_url":"https://www.onsemi.com/download/data-sheet/pdf/2n3904-d.pdf","candidate_pdf_sha256":SHA,
        "candidate_pin_roles":{"1":"E","2":"B","3":"C"},"candidate_numbered_roles_only":mapping,
        "BOM_transistor_population":None,"documented_gain_conditions_at_1V_VCE_25C_mA_min_max":[[.1,40,None],[1,70,None],[10,100,300]],
        "prior_tail_sha256":PRIOR_SHA,"positive_tail_and_rail_admitted":len(admitted),
        "total_tail_below_lowest_documented_collector_current_test_count":len(below),
        "actual_fitted_manufacturer_gain_or_package_pinout_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--manufacturer",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.manufacturer),sort_keys=True,separators=(",",":"),allow_nan=False))
