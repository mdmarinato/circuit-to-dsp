"""Independent new actual translated-output grid for frozen stable 5/6 fit."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_output_fit import TRAIN,HOLDOUT,CASES,GAIN,SOURCE,LOAD,RAIL,LIMITS,evaluate,SCALE_HZ
from scripts.check_len_filter2_finite_signal import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FIT_SHA="17b66a16c03571e6ea23b9f9d357763cf73088b980cedfd83d11128201d1e43c"
FREQS=(23,95,405,1340,2650,5300,11110,15340,18310)
def key(v):return v["channel"],v["mode"],v["frequency_resistance_fraction"],v["Q_resistance_fraction"]
def selected():
    raw=(ROOT/"database/source-revision-audits/len-filter2-output-fit-361.json").read_bytes()
    if sha256(raw).hexdigest()!=FIT_SHA:raise ValueError("Exact prior output fit receipt differs.")
    r=json.loads(raw);rows=[v for v in r["rows"] if v["order"]==[5,6]]
    if len(rows)!=24 or {key(v) for v in rows}!=set(CASES) or any(v["fit"]["status"]!="fit" or v["holdout_pass"] is not True for v in rows):raise ValueError("Exact candidate population differs.")
    if (r["rail_v"],r["gain_resistance_fraction"],r["source_ohm"],r["load_ohm"],r["scale_hz"])!=(RAIL,GAIN,SOURCE,LOAD,SCALE_HZ):
        raise ValueError("Exact fixed profile boundary differs.")
    return {key(v):v["fit"] for v in rows}
def measure(directory,model_path):
    if set(FREQS)&(set(TRAIN)|set(HOLDOUT)):raise ValueError("New holdout overlaps prior fit.")
    switch_review(directory);fit=selected();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    decks={str(i):finite_deck(model,m,f,q,GAIN,SOURCE,LOAD,RAIL) for i,(_,m,f,q) in enumerate(CASES)}
    actual=ac_responses(decks,FREQS,probes=("out",));rows=[]
    for i,(channel,mode,f,q) in enumerate(CASES):
        target=np.asarray(actual[str(i)])[:,0];v=evaluate(fit[(channel,mode,f,q)],FREQS)
        ratio=v/target;db=float(np.max(abs(20*np.log10(abs(ratio)))));deg=float(np.max(abs(np.angle(ratio,deg=True))))
        rows.append({"channel":channel,"mode":mode,"frequency_resistance_fraction":f,"Q_resistance_fraction":q,
                     "actual_AC_v":[[float(z.real),float(z.imag)] for z in target],"max_db":db,"max_deg":deg,
                     "pass":db<=LIMITS[0] and deg<=LIMITS[1]})
    return {"scope":"actual_independent_Filter2_frozen_5_over_6_output_fit_holdout_only","fit_receipt_sha256":FIT_SHA,
            "frequencies_hz":FREQS,"limits_db_deg":LIMITS,"rows":rows,"actual_switch_bridge_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
