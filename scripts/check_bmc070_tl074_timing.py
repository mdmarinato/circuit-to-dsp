"""Translated candidate trigger and output comparator with conditional timing branch."""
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
RATE=2000
FRAMES=2048
RD=20.
def stimulus(hold):
    x=np.zeros(FRAMES);x[1:hold+1]=5.
    return x
def deck(model,rail,length):
    series=2700 if rail==12 else 3300
    lines=[".netlist",f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}","Rinput in 0 100k","Rtop vp th 100k","Rbottom th 0 1k",
           f"Vlength len 0 {length}","Xtrigger in th vp vn raw TL074",
           f"Bcharge raw timing I=max((v(raw)-0.7-v(timing))/{RD},0)","Ctiming timing 0 10u","Rbleed timing 0 100k",
           "Xoutput timing len vp vn out_raw TL074",
           f"Bswitch out_raw 0 I=max((v(out_raw)-0.7)/{series+2200},0)",
           "Bled out_raw 0 I=max((v(out_raw)-1.7)/1000,0)",
           f"Bterminal out 0 V=max(v(out_raw)-0.7,0)*{2200/(series+2200):.17g}"]
    return "\n".join(lines+model.strip().splitlines()+[".end",""])
def measure(tl074):
    m=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for rail,hold,length in itertools.product((12.,15.),(10,100),(1.,4.,8.)):
        x=stimulus(hold);_,_,g=diode_probes(deck(m,rail,length),x,RATE,("th","raw","timing","out_raw","out"),sweep=False)
        timing=g["timing"];candidate=g["out"]>2.5;ideal=timing>length
        current=np.maximum((g["raw"]-.7-timing)/RD,0.)
        rows.append({"forced_rail_v":rail,"direct_T_hold_samples":hold,"imposed_length_threshold_v":length,
                     "timing_cap_peak_v":float(np.max(timing)),"peak_sampled_conditional_charge_a":float(np.max(current)),
                     "candidate_peak_output_v":float(np.max(g["out"])),"ideal_cap_sign_samples":int(np.count_nonzero(ideal)),
                     "candidate_terminal_above_2_5v_samples":int(np.count_nonzero(candidate)),
                     "sign_state_mismatch_samples":int(np.count_nonzero(ideal!=candidate)),
                     "candidate_active_at_end":bool(candidate[-1]),"ideal_active_at_end":bool(ideal[-1]),
                     "trace_sha256":sha256(np.column_stack(tuple(g.values())).astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC070_translated_TL074_two_comparators_original_timing_RC_forced_direct_T_and_length",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"rate_hz":RATE,"frames_per_case":FRAMES,
            "conditional_diode_series_ohm":RD,"exact_ideal_sign_matches":sum(q["sign_state_mismatch_samples"]==0 for q in rows),
            "exact_ideal_sign_refusals":sum(q["sign_state_mismatch_samples"]!=0 for q in rows),
            "candidate_censored_active_cases":sum(q["candidate_active_at_end"]for q in rows),
            "native_POLY_engine_qualified":False,"12v_extrapolation_diagnostic":True,
            "actual_diode_current_limit_shared_package_gate_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
