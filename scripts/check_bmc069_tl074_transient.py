"""Conditional translated TL074 candidate driven by original edge RC network."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import model_bytes,translate_linear_poly,TL074_SHA
from scripts.spice_decks import diode_probes
RATE=192000
FRAMES=2048
def stimulus(amp,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=amp
    return x
def deck(model,rail,load):
    bottom=2200 if load is None else 1/(1/2200+1/load)
    lines=[".netlist",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}",
           "Cinput in edge 10n","Redge edge 0 100k","Rtp vp thp 100k","Rbp thp 0 1k",
           "Rtn vn thn 100k","Rbn thn 0 1k",
           "Xrise edge thp vp vn rise TL074","Xfall thn edge vp vn fall TL074"]
    for name in ("rise","fall"):
        lines.extend([f"Bsignal{name} {name} 0 I=max((v({name})-0.7)/{2700+bottom:.17g},0)",
                      f"Bled{name} {name} 0 I=max((v({name})-1.7)/1000,0)",
                      f"Bterminal{name} {name}out 0 V=max(v({name})-0.7,0)*{bottom/(2700+bottom):.17g}"])
    return "\n".join(lines+model.strip().splitlines()+[".end",""])
def measure(tl074):
    m=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    rows=[]
    for rail,load,amp,hold in itertools.product((12.,15.),(None,10000.),(1.,5.),(256,)):
        x=stimulus(amp,hold);_,_,g=diode_probes(deck(m,rail,load),x,RATE,("edge","thp","thn","riseout","fallout"),sweep=False)
        ideal=np.column_stack((g["edge"]>g["thp"],g["edge"]<g["thn"]))
        actual=np.column_stack((g["riseout"]>2.5,g["fallout"]>2.5))
        counts=[int(np.count_nonzero(ideal[:,j]))for j in range(2)]
        observed=[int(np.count_nonzero(actual[:,j]))for j in range(2)]
        mismatch=[int(np.count_nonzero(ideal[:,j]!=actual[:,j]))for j in range(2)]
        rows.append({"forced_rail_v":rail,"imposed_output_load_ohm":load,"input_amplitude_v":amp,"hold_samples":hold,
            "ideal_sign_sample_counts":counts,"candidate_terminal_above_imposed_2_5v_counts":observed,"sample_state_mismatches":mismatch,
            "peak_terminal_v":[float(np.max(g["riseout"])),float(np.max(g["fallout"]))],
            "exact_ideal_state_match":sum(mismatch)==0,"trace_sha256":sha256(np.column_stack(tuple(g.values())).astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC069_single_input_edge_with_two_translated_TL074_candidate_sections_and_conditional_outputs",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"frames_per_case":FRAMES,"sample_rate_hz":RATE,"imposed_observation_threshold_v":2.5,
            "exact_ideal_matches":sum(q["exact_ideal_state_match"]for q in rows),"exact_ideal_refusals":sum(not q["exact_ideal_state_match"]for q in rows),
            "native_POLY_engine_qualified":False,"candidate_12v_extrapolation_diagnostic":True,
            "actual_comparator_overload_recovery_and_shared_package_physical_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
