"""Independent actual ngspice held-out DC stimuli vs compiled ideal hosts."""
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_ideal_spreader_runtime import profiles,render,oracle,JS_LIMIT,FLOAT_LIMIT
from scripts.check_bmc041_four_outputs import deck,run,LIMIT
PRIOR="f3864b5f9ced6fd5a49da0aa2c2068a0163f6d61ff1cd8d5e4a7e16fab7b1b79"
DRIVES=((-0.87,0.31),(-0.19,-0.73),(0.23,0.97),(0.79,-0.41),(0,0.61),(0.51,0),(-0.33,0.11),(0.91,0.89))

def measure():
    raw=(ROOT/"database/source-revision-audits/ideal-spreader-runtime-793.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior host receipt differs")
    previous=json.loads(raw);p=profiles();rows=[]
    x=np.tile(np.asarray(DRIVES),(16,1))
    for row in previous["rows"]:
        i=row["profile_index"];r=p[i]
        j,c=render(r,x);want=oracle(r,x)
        for k,d in enumerate(DRIVES):
            actual=np.asarray(run(deck(r["rail_v"],r["electrical_fractions"],d,r["main_source_ohm"],r["receiver_loads_ohm"]))[-4:])
            a=want[k];je=float(np.max(abs(j[k::8]-actual)));ce=float(np.max(abs(c[k::8]-actual)))
            sim=float(np.max(abs(actual-a)))
            rows.append({"profile_index":i,"forced_main_cv_v":d,"ngspice_output_v":actual.tolist(),"oracle_output_v":a.tolist(),
                         "ngspice_oracle_error_v":sim,"js_ngspice_error_v":je,"native_ngspice_error_v":ce,
                         "simulator_pass":sim<=LIMIT,"js_pass":je<=JS_LIMIT,"native_pass":ce<=FLOAT_LIMIT,
                         "all_pass":sim<=LIMIT and je<=JS_LIMIT and ce<=FLOAT_LIMIT})
    return {"scope":"actual_ngspice_heldout_four_output_DC_vs_generic_fixed_Vult_JS_native",
            "prior_receipt_sha256":PRIOR,"prior_rail_refusals_retained":22,"prior_numeric_refusals_retained":1,
            "refused_profile_indices":previous["refused_profile_indices"],"rows":rows,"simulator_limit_v":LIMIT,
            "js_limit_v":JS_LIMIT,"native_float32_limit_v":FLOAT_LIMIT,"unique_scalar_comparisons_per_host":len(rows)*4,
            "simulator_passes":sum(r["simulator_pass"]for r in rows),"js_passes":sum(r["js_pass"]for r in rows),
            "native_passes":sum(r["native_pass"]for r in rows),"all_passes":sum(r["all_pass"]for r in rows),
            "actual_TL07xx_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
