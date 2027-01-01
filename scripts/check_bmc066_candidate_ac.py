"""Conditionally translated TI TL072 family dual follower, six loaded outputs."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_intake import pinned
from scripts.check_bmc066_six_outputs import deck,reference,PROBES,MASKS
from scripts.check_bmc047_tl074_boundary import compare
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_bmc066_six_outputs import LOADS
RAILS=(12.,15.)
DRIVES=((1.,0.),(0.,1.),(1.,-1.))
LOAD_CASES=(((0.,0.),LOADS[0]),((10000.,2000.),LOADS[1]))
FREQS=(20,100,1000,10000,20000,40000,60000)
def candidate(rail,mask,drive,rs,load,model):
    lines=[".netlist",f"Vp vp 0 DC {rail}",f"Vn vn 0 DC {-rail}"]
    for line in deck(mask,drive,rs,load)[1:-2]:
        a=line.split()
        if a[0].startswith("Vsource"):
            v=float(a[3])
            lines.append(" ".join(a[:3]+["DC","0","AC",str(abs(v)),str(180 if v<0 else 0)]))
        elif a[0].startswith("Ebuf"):
            n,out,_,pos,neg,_gain=a
            lines.append(f"X{n[1:]} {pos} {neg} vp vn {out} TL072")
        else:lines.append(line)
    if sum(x.startswith("X")for x in lines)!=2:raise ValueError("Original two amplifier sections differ")
    return "\n".join([*lines,*model.strip().splitlines(),".end",""])
def measure(directory,model_file):
    d=pinned(directory);model=translate_linear_poly(model_bytes(model_file,TL072_SHA))
    cases=list(itertools.product(RAILS,MASKS,DRIVES,LOAD_CASES))
    vals=ac_responses({str(i):candidate(rail,mask,drive,*load,model)for i,(rail,mask,drive,load)in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(rail,mask,drive,(rs,load))in enumerate(cases):
        wants=[complex(v)for v in reference(mask,drive,rs,load)]
        for hz,actual in zip(FREQS,vals[str(i)]):
            checks=[compare(a,w)for a,w in zip(actual,wants)]
            rows.append({"forced_rail_v":rail,"patched_inputs":mask,"input_AC_vector":drive,"source_ohm":rs,"output_loads_ohm":load,
                         "frequency_hz":hz,"actual":[[v.real,v.imag]for v in actual],"ideal":[[v.real,v.imag]for v in wants],
                         "checks":checks,"pass":all(q["pass"]for q in checks)})
    return {"scope":"BMC066_conditional_TL072_family_translated_dual_follower_AC_forced_rails",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"candidate_model_sha256":TL072_SHA,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"observation_passes":sum(q["pass"]for r in rows for q in r["checks"]),
            "null_observations":sum(q["null_error"]is not None for r in rows for q in r["checks"]),
            "null_passes":sum(q["null_error"]is not None and q["pass"]for r in rows for q in r["checks"]),
            "limits":{"db":.1,"phase_deg":2.,"null_v_per_v":.001},"native_POLY_engine_qualified":False,
            "12V_extrapolation_diagnostic":True,"actual_fitted_part_supply_and_board_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--model",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.model),sort_keys=True,separators=(",",":"),allow_nan=False))
