"""Conditional SSI2164 datasheet-scale boundary into actual output stages.

Use actual CP489 unloaded TL074 control observations, exact input resistor
and nominal manufacturer gain slope only. Refuse any row beyond published
range; no clipping, extrapolation, transistor model, or measured chip gain.
The computed currents are diagnostic source values into translated TL074,
never an SSI2164 DSP model or an exported profile.
"""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_output_normals import deck,audit,reference,CURRENT
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
PRIOR_SHA="cdf24558afe307b5d36778640eb501014dba5a47cecda743ebcb734da0b7f4b0"
PART_SHA="91d4c3270f5268a719b0aee4f078d2277726d953240a661d6e8baef7db79402b"
MASKS=((False,False,False),(True,False,True),(True,True,True))
FREQS=(137,911,3103)
INPUT_PEAK_V=1.
LIMIT=.01

def currents(gains):
    if len(gains)!=4 or any(not -100<=v<=20 for v in gains):raise ValueError("Conditional gain outside manufacturer range.")
    return [INPUT_PEAK_V/49900*10**(g/20) for g in gains]

def variant(model,mask,cs):
    s=deck(model,mask,1)
    for i,c in enumerate(cs,1):
        prior=f"I{i} 0 current{i} AC {CURRENT if i==1 else 0:.17g}"
        if s.count(prior)!=1:raise ValueError("Exact prior current source seam differs.")
        s=s.replace(prior,f"I{i} 0 current{i} AC {c:.17g}")
    return s

def expected(mask,cs,hz):
    return sum((np.asarray(reference(mask,i,hz))*(c/CURRENT) for i,c in enumerate(cs,1)),np.zeros(4,dtype=complex))

def measure(directory,model_path):
    prior=(ROOT/"database/source-revision-audits/len-vca4-cv-amplifiers-489.json").read_bytes()
    part=(ROOT/"database/source-revision-audits/len-vca4-parts-485.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA or sha256(part).hexdigest()!=PART_SHA:raise ValueError("Exact earlier control or primary facts receipt differs.")
    source=json.loads(prior);facts=json.loads(part)
    if facts["manufacturer_nominal_gain_scale_v_per_db"]!=-.033 or facts["manufacturer_gain_range_db"]!=[-100,20]:raise ValueError("Exact manufacturer scale differs.")
    audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA));eligible=[];refused=[]
    for i,r in enumerate(source["rows"]):
        gains=[-v/.033 for v in r["actual_control_v"]]
        if gains!=r["conditional_nominal_gain_db"]:raise ValueError("Exact prior nominal scale differs.")
        try:cs=currents(gains)
        except ValueError:refused.append({"prior_row_index":i,"gain_db":gains,"reason":"at least one conditional nominal gain outside manufacturer range"})
        else:eligible.append((i,cs))
    cases=list(itertools.product(eligible,MASKS))
    a=ac_responses({str(i):variant(model,m,cs) for i,((_,cs),m) in enumerate(cases)},FREQS,probes=("out1","out2","out3","out4"))
    rows=[]
    for i,((idx,cs),mask) in enumerate(cases):
        want=np.asarray([expected(mask,cs,hz) for hz in FREQS]);observed=np.asarray(a[str(i)]);err=float(np.max(abs(want-observed)))
        rows.append({"prior_row_index":idx,"output_normal_mask":mask,"conditional_forced_currents_A":cs,"max_absolute_error_v":err,"pass_output_only":err<=LIMIT})
    return {"scope":"conditional_published_nominal_scale_forced_current_bridge_not_chip_model",
        "control_receipt_sha256":PRIOR_SHA,"manufacturer_receipt_sha256":PART_SHA,"output_model_sha256":TL074_SHA,
        "input_peak_v":INPUT_PEAK_V,"conditional_ideal_input_current_A":INPUT_PEAK_V/49900,
        "eligible_prior_rows":len(eligible),"refused_before_output_simulation":refused,
        "rows":rows,"frequencies_hz":FREQS,"output_comparisons":len(rows)*len(FREQS)*4,"limit_v":LIMIT,
        "actual_SSI2164_gain_qualified":False,"actual_SSI2164_control_loading_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
