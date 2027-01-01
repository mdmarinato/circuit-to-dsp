"""Translated TL074 family candidate six-stage stock four-input line AC."""
import argparse
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_mix import deck,reference,PROFILES,DRIVES,LOADS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc047_tl074_boundary import compare,DB_LIMIT,PHASE_LIMIT,NULL_LIMIT
from scripts.spice_decks import ac_responses
FREQS=(20,100,1000,5000,10000,20000,40000)
RAILS=(12.,15.)
def candidate(profile,drive,loads,rail,model):
    lines=[]
    for l in deck(profile,drive,loads)[1:-2]:
        a=l.split()
        if a[0].startswith("Vdrive"):
            v=float(a[-1]);lines.append(" ".join(a[:3]+["DC","0","AC",str(abs(v)),str(180 if v<0 else 0)]))
        elif a[0].startswith(("Gamp","Ramp")):continue
        elif a[0].startswith("Ebuffer"):
            tag=a[0].removeprefix("Ebuffer")
            minus=f"minus{tag}" if tag.isdigit()else f"{tag}BUSS"
            lines.append(f"Xamp{tag} 0 {minus} vp vn {a[1]} TL074")
        else:lines.append(l)
    if sum(q.startswith("Xamp")for q in lines)!=6:raise ValueError("Six independent candidate sections required")
    return "\n".join([".netlist",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",*lines,*model.strip().splitlines(),".end",""])
def measure(tl074):
    m=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    cases=list(itertools.product((PROFILES[0],PROFILES[1],PROFILES[3]),DRIVES[:3],LOADS[:2],RAILS))
    # Compare six gain/output nodes; summing nodes are conditional, not a useful ratio guard.
    indices=(0,1,2,3,6,7,8,9);probes=tuple(PROBES[j]for j in indices)
    got=ac_responses({str(i):candidate(*c,m)for i,c in enumerate(cases)},FREQS,probes=probes)
    rows=[]
    for i,(profile,drive,loads,rail)in enumerate(cases):
        w=[complex(reference(profile,drive,loads)[k])for k in indices]
        for f,a in zip(FREQS,got[str(i)]):
            checks=[compare(x,y)for x,y in zip(a,w)]
            rows.append({"profile":profile,"forced_AC_input_vector":drive,"load_ohm":loads,"rail_v":rail,"frequency_hz":f,
                         "actual":[[q.real,q.imag]for q in a],"checks":checks,"pass":all(q["pass"]for q in checks)})
    return {"scope":"BMC054_translated_TL074_six_independent_sections_stock_line_AC_no_headphones",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"passes":sum(q["pass"]for q in rows),
            "observation_count":len(rows)*len(probes),"observation_passes":sum(q["pass"]for r in rows for q in r["checks"]),
            "limits":{"db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_v_per_v":NULL_LIMIT},"probes":probes,
            "native_POLY_engine_qualified":False,"12V_extrapolation_diagnostic":True,
            "actual_shared_package_headphone_and_board_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
