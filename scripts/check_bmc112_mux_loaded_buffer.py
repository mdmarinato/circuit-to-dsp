"""Fixed candidate on-resistance values under imposed buffer input load."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc112_cmos_candidates import HASHES
A=100000.
LIMIT=1e-8
CASES=((10.,180.),(10.,400.),(15.,125.),(15.,240.))
INLOADS=(None,1000000.,100000.)
WIPERS=(0.,2.777777777777778,5.)
OUTLOADS=(10000.,100000.)
def reference(v,r,il,ol):
    m=v if il is None else v*il/(r+il)
    b=A*m/(1+A);return [m,b,b*ol/(ol+1000)]
def deck(v,r,il,ol):
    lines=["BMC112 candidate fixed resistance and imposed input load",f"Vw w 0 {v}",f"Ron w mux {r}",
        "Gbuf 0 internal mux buf 1",f"Rgain internal 0 {A}","Ebuf buf 0 internal 0 1","Rout buf out 1k",f"Rload out 0 {ol}"]
    if il is not None:lines.append(f"Rin mux 0 {il}")
    return lines+[".op",".end"]
def measure(directory):
    p=Path(directory)/"cd4051b.pdf"
    if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=HASHES["cd4051b.pdf"]:raise ValueError("Exact TI candidate document required")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True).split())
    for phrase in ("10V 25°C 180 400","15V 25°C 125 240"):
        if phrase not in s:raise ValueError("Candidate resistance row differs")
    rows=[]
    for (supply,r),v,il,ol in itertools.product(CASES,WIPERS,INLOADS,OUTLOADS):
        w=reference(v,r,il,ol);g=spice(deck(v,r,il,ol),("mux","buf","out"))
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"manufacturer_test_supply_v":supply,"imposed_fixed_switch_ohm":r,"forced_wiper_v":v,"imposed_buffer_input_ohm":il,
            "load_ohm":ol,"expected_v":w,"actual_v":g,"error_v":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC112_TI_candidate_fixed_resistance_values_imposed_wiper_and_buffer_load",
        "candidate_pdf_sha256":HASHES["cd4051b.pdf"],"candidate_test_conditions":[[10,180,400],[15,125,240]],
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "actual_12V_switch_resistance_and_buffer_input_load_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
