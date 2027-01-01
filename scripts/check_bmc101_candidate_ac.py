"""Translated TL074 family candidate joined BMC101 gain-path AC, forced branches."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_gain_ac import deck
from scripts.check_bmc101_joined_ac import reference
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_bmc047_tl074_boundary import compare,DB_LIMIT,PHASE_LIMIT,NULL_LIMIT
from scripts.spice_decks import ac_responses
FRACTIONS=(0.,.01,.1,.5,1.)
RAILS=(12.,15.)
SOURCES=(330.,22000.)
LOADS=(2200.,47000.)
FREQS=(20,100,250,1000,5000,10000,20000)
PROBES=("plus","out","out2","aud")

def candidate(fraction,rail,source,load,model):
    orig=deck(fraction,source).splitlines()
    amp="Eamp out 0 plus minus 1000000000.0"
    if orig.count(amp)!=1:raise ValueError("Original amplifier stamp changed")
    lines=[s if s!=amp else "Xfirst plus minus vp vn out TL074"for s in orig if s and s!=".end"]
    lines += [f"Vp vp 0 {rail}",f"Vn vn 0 {-rail}","Csecond out coupling .1u","Rinput2 coupling minus2 10k",
              "Rfeedback2 minus2 out2 47k","Xsecond 0 minus2 vp vn out2 TL074","Rseries out2 aud 1k",f"Rload aud 0 {load}",
              *model.strip().splitlines(),".end",""]
    return "\n".join(lines)

def measure(tl074):
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    cases=list(itertools.product(FRACTIONS,RAILS,SOURCES,LOADS))
    values=ac_responses({str(i):candidate(*c,model)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(fraction,rail,source,load)in enumerate(cases):
        for hz,actual in zip(FREQS,values[str(i)]):
            want=reference(fraction,source,load,hz);checks=[compare(a,w)for a,w in zip(actual,want)]
            rows.append({"electrical_fraction":fraction,"forced_rail_v":rail,"imposed_source_ohm":source,"output_load_ohm":load,
                         "frequency_hz":hz,"actual":[[q.real,q.imag]for q in actual],
                         "ideal":[[q.real,q.imag]for q in want],"checks":checks,"pass":all(q["pass"]for q in checks)})
    return {"scope":"BMC101_conditional_translated_TL074_family_joined_AC_both_diode_branches_open",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "observation_passes":sum(q["pass"]for r in rows for q in r["checks"]),"observation_count":len(rows)*len(PROBES),
            "limits":{"db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_v_per_v":NULL_LIMIT},
            "native_POLY_engine_qualified":False,"12V_extrapolation_diagnostic":True,
            "actual_capsule_opamp_power_diode_states_and_hardware_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
