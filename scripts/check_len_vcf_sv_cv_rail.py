"""Separate diagnostic op-amp supply headroom on exact CP475 refusals.

Front-panel and trim rails remain original +/-12 V. Only isolated macro
power pins at +/-15 V in the new bench are changed; not a hardware repair,
not original circuit qualification. All original failures remain.
"""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_cv_tl074 import deck,run,reference,LIMITS,audit_chain
from scripts.check_len_vcf_sv_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
PRIOR_SHA="ab4a1907160313b93d0c35761f56d96a6d438a37448da1bf4f6f10fd02d98941"

def variant(lines):
    out=[];changed=0
    for line in lines:
        if line.startswith(("Xfreq ","Xresd ","Xresa ")):
            if " rail neg " not in line:raise ValueError("Expected exact op-amp pin seam.")
            out.append(line.replace(" rail neg "," vp vn "));changed+=1
        else:out.append(line)
    if changed!=3:raise ValueError("Expected exactly three isolated macro supplies.")
    out[1:1]=["Vopplus vp 0 15","Vopminus vn 0 -15"]
    return out

def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-vcf-sv-cv-tl074-475.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Original CP475 receipt changed.")
    old=json.loads(raw);audit_chain(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    for i,r in enumerate(old["rows"]):
        if r["pass"]:continue
        args=(r["fixed_fraction"],r["pitch_normal"],r["stimuli_v"],r["tune_trim_ohm"])
        want=reference(*args)
        if want.tolist()!=r["ideal"]:raise ValueError("Exact original independent reference changed.")
        actual=run(variant(deck(model,*args)))["values"];err=abs(np.asarray(actual)-want)
        rows.append({"prior_row_index":i,"prior_pass":False,"prior_ideal_beyond_12V":r["ideal_requires_output_beyond_rail"],
                     "ideal_beyond_diagnostic_15V":bool(np.any(abs(want[:3])>15.)),"prior_actual":r["actual"],
                     "ideal":want.tolist(),"diagnostic_actual":actual,"absolute_errors":err.tolist(),
                     "pass_diagnostic_only":bool(np.all(err<=LIMITS))})
    return {"scope":"actual_isolated_TL074_diagnostic_supply_headroom_only","prior_receipt_sha256":PRIOR_SHA,
            "original_supply_v":12,"diagnostic_macro_supply_v":15,"panel_and_trim_supply_unchanged_v":12,
            "limits":LIMITS.tolist(),"rows":rows,"prior_refusals_preserved":True,
            "CEM3320_control_law_qualified":False,"actual_original_circuit_repaired":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
