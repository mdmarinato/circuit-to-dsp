"""Candidate manufacturer zener test-current domain versus forced circuit current budget."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
DATASHEET_SHA="eb8913e493841b5d9e32c25ee452764810d6a2acb8f800203f8953df28203f79"
CANDIDATES={"1N4732A":{"nominal_v":4.7,"test_current_a":.053,"knee_test_a":.001},
            "1N4733A":{"nominal_v":5.1,"test_current_a":.049,"knee_test_a":.001}}
LIMIT=1e-10

def spice(v):
    lines=["BMC101 forced post-coupling input and ideal summing node",f"Vinput coupling 0 {v}","Rinput coupling minus 10k","Vsense minus 0 0",".op",".end"]
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES=('i(vsense)',);print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"][0]

def measure(directory,datasheet):
    original=pinned(directory);path=Path(datasheet)
    if path.is_symlink()or sha256(path.read_bytes()).hexdigest()!=DATASHEET_SHA:raise ValueError("Pinned manufacturer PDF differs")
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(path),"-"],text=True).split())
    for name,values in CANDIDATES.items():
        line=f"{name} {values['nominal_v']} {int(values['test_current_a']*1000)} 1"
        if line not in text:raise ValueError("Manufacturer candidate test table differs")
    rows=[]
    for sign,amplitude in itertools.product((-1,1),(.5,1.,5.,12.,15.)):
        v=sign*amplitude;got=spice(v);want=v/10000;err=abs(got-want)
        rows.append({"imposed_post_coupling_v":v,"expected_input_current_a":want,"actual_input_current_a":got,
                     "max_error_a":err,"pass":err<=LIMIT,
                     "conditional_zener_current_upper_a":abs(want),
                     "nominal_test_current_in_bound":{name:abs(want)>=q["test_current_a"]for name,q in CANDIDATES.items()}})
    return {"scope":"BMC101_candidate_zener_test_current_vs_conditional_bounded_input_budget_only",
            "source_sha256":sha256(original["documentation.pdf"]).hexdigest(),"manufacturer_pdf_sha256":DATASHEET_SHA,
            "manufacturer_candidates":CANDIDATES,"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_a":LIMIT,"maximum_imposed_input_current_a":.0015,
            "conditional_budget_below_nominal_test_current":all(not any(q["nominal_test_current_in_bound"].values())for q in rows),
            "actual_fitted_part_or_low_current_reverse_curve_qualified":False,
            "clipping_voltage_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--datasheet",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.datasheet),sort_keys=True,separators=(",",":"),allow_nan=False))
