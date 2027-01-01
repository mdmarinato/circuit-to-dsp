"""Pinned TI candidate CD4024B/CD4051B roles and settled address semantics."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc112_signal_roles import measure as visible
HASHES={"cd4024b.pdf":"53a3699656a7e9d85c242ef1a67e7e9d5440dc06e11665a6945d2f3b035d8e17",
        "cd4051b.pdf":"f8e437523a059347d0a9ab4ee729b2334303681f334aeb896067d6e0af78e52d"}
COUNTER={"1":"CLOCK","2":"RESET","3":"Q7","4":"Q6","5":"Q5","6":"Q4","7":"VSS","8":"NC",
    "9":"Q3","10":"NC","11":"Q2","12":"Q1","13":"NC","14":"VDD"}
MUX={"1":"CH4","2":"CH6","3":"COM","4":"CH7","5":"CH5","6":"INH","7":"VEE","8":"VSS",
    "9":"C","10":"B","11":"A","12":"CH3","13":"CH0","14":"CH1","15":"CH2","16":"VDD"}
def measure(directory):
    directory=Path(directory)
    for name,sha in HASHES.items():
        p=directory/name
        if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError("Pinned candidate differs")
    a=" ".join(subprocess.check_output(["pdftotext","-layout",str(directory/"cd4051b.pdf"),"-"],text=True).split())
    for phrase in ("Table 4-1. Pin Functions CD4051B","13 CH 0 IN/OUT","15 CH 2 IN/OUT","6 INH",
        "11 A I Channel select A","0 1 1 1 7","1 X X X None"):
        if phrase not in a:raise ValueError("Candidate mux table differs: "+phrase)
    # Counter PDF p1 is raster; role table and negative-edge/reset description were visually reviewed.
    r=visible(directory);rows=[]
    for pin,n in r["counter_visible_signal_pins"].items():
        expected="CLOCK"if pin=="1"else"RESET"if pin=="2"else n.split("_")[0]
        rows.append({"candidate":"CD4024B","pin":pin,"drawn_role":n,"datasheet_role":COUNTER[pin],"match":COUNTER[pin]==expected})
    for div,roles in r["mux_visible_signal_pins"].items():
        for pin,n in roles.items():
            expected=f"CH{int(n[4:])-1}"if n.startswith("step")else "COM"if n.startswith("mux")else "INH"if n=="gnd"else {"11":"A","10":"B","9":"C"}[pin]
            rows.append({"candidate":"CD4051B","divider":div,"pin":pin,"drawn_role":n,"datasheet_role":MUX[pin],"match":MUX[pin]==expected})
    return {"scope":"BMC112_TI_CMOS_candidate_documented_roles_and_settled_semantics_not_fitted",
        "manufacturer_sha256":HASHES,"manufacturer_urls":["https://www.ti.com/lit/ds/symlink/cd4024b.pdf","https://www.ti.com/lit/ds/symlink/cd4051b.pdf"],
        "counter_candidate_role_table":COUNTER,"mux_candidate_role_table":MUX,"rows":rows,"matches":sum(q["match"]for q in rows),
        "counter_negative_edge":True,"reset_high_clears_all_bits":True,
        "mux_truth_table_CBA":[[i>>2,(i>>1)&1,i&1,i]for i in range(8)],"inhibit_high_disables_all":True,
        "actual_fitted_orderables_and_ripple_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
