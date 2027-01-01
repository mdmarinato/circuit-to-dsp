"""Translated TL074 family left headphone small-signal model, loaded boundary."""
import argparse
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_left_headphone_ac import deck,reference,FRACTIONS,LOADS,FREQS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc047_tl074_boundary import compare,DB_LIMIT,PHASE_LIMIT,NULL_LIMIT
from scripts.spice_decks import ac_responses
RAILS=(12.,15.)
def candidate(rail,frac,load,model):
    original=deck(frac,load).splitlines()
    stamps={"Gamp 0 internal wiper buf 1","Ramp internal 0 1e9","Ebuffer buf 0 internal 0 1"}
    if not stamps.issubset(original):raise ValueError("Ideal follower stamp changed")
    lines=[s for s in original if s and s!=".end"and s not in stamps]
    return "\n".join([*lines,f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}","Xbuffer wiper buf vp vn buf TL074",
        *model.strip().splitlines(),".end",""])
def measure(tl074):
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    cases=list(itertools.product(RAILS,FRACTIONS,LOADS))
    got=ac_responses({str(i):candidate(*c,model)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(rail,frac,load)in enumerate(cases):
        for f,a in zip(FREQS,got[str(i)]):
            w=reference(frac,load,f);checks=[compare(x,y)for x,y in zip(a,w)]
            rows.append({"forced_rail_v":rail,"electrical_volume_fraction":frac,"imposed_load_ohm":load,"frequency_hz":f,
                         "actual":[[q.real,q.imag]for q in a],"ideal":[[q.real,q.imag]for q in w],
                         "checks":checks,"pass":all(r["pass"]for r in checks)})
    return {"scope":"BMC054_left_headphone_translated_TL074_candidate_conditional_AC_resistive_load_only",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "observation_passes":sum(q["pass"]for r in rows for q in r["checks"]),"observation_count":len(rows)*len(PROBES),
            "limits":{"db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_v_per_v":NULL_LIMIT},
            "native_POLY_engine_qualified":False,"12V_extrapolation_diagnostic":True,
            "actual_large_signal_current_output_safety_or_right_headphone_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
