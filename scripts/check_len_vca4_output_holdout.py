"""Fresh disjoint frequencies and external loads for isolated VCA output mix.

Keep the exact original masks/current/source values and CP486 limits. New
external load boundaries are separate diagnostics; do not erase failures.
"""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_output_normals import MASKS,deck,audit,CURRENT,LOAD,LIMIT_DB,LIMIT_DEG,ZERO_LIMIT
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
PRIOR_SHA="289dcaadc97c1444491b188abfb3c29a7e1a0cd9cb123297e0c99e9437ae1049"
FREQS=(25,230,2310,7600,12000,19900)
LOADS=(10000,1000000)

def variant(model,mask,drive,load):
    rows=deck(model,mask,drive).splitlines()
    count=0
    for i,r in enumerate(rows):
        if r.startswith("Rload"):
            if not r.endswith(f" 0 {LOAD}"):raise ValueError("Original output load seam differs.")
            rows[i]=r[:-len(str(LOAD))]+str(load);count+=1
    if count!=1+sum(not b for b in mask):raise ValueError("Unexpected patched output count.")
    return "\n".join(rows)+"\n"

def reference(mask,drive,hz,load):
    prior=0j;out=[]
    for ch in range(1,5):
        direct=CURRENT*20000/(1+2j*np.pi*hz*20000*100e-12) if ch==drive else 0j
        r=47000 if ch<4 and mask[ch-1] else load
        jack=(direct+prior)*r/(r+1000);out.append(jack)
        prior=jack if ch<4 and mask[ch-1] else 0j
    return out

def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-vca4-output-normals-486.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact original output refusal receipt differs.")
    p=json.loads(raw)
    if set(FREQS)&{v["hz"] for v in p["rows"]} or LOAD in LOADS:raise ValueError("Holdout not disjoint.")
    audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product(MASKS,range(1,5),LOADS))
    a=ac_responses({str(i):variant(model,*v) for i,v in enumerate(cases)},FREQS,probes=("out1","out2","out3","out4"))
    rows=[]
    for i,(mask,drive,load) in enumerate(cases):
        for f,obs in zip(FREQS,a[str(i)]):
            for ch,(z,t) in enumerate(zip(obs,reference(mask,drive,f,load)),1):
                row={"mask":mask,"drive":drive,"patched_load_ohm":load,"hz":f,"output_channel":ch}
                if abs(t)==0:row.update(zero_target=True,absolute_error_v=float(abs(z)),**{"pass":bool(abs(z)<=ZERO_LIMIT)})
                else:
                    ratio=z/t;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=LIMIT_DB and deg<=LIMIT_DEG})
                rows.append(row)
    return {"scope":"actual_isolated_translated_quad_VCA_output_mix_disjoint_load_frequency_holdout","prior_sha256":PRIOR_SHA,
        "model_sha256":TL074_SHA,"frequencies_hz":FREQS,"loads_ohm":LOADS,"forced_current_A":CURRENT,
        "limit_db":LIMIT_DB,"limit_deg":LIMIT_DEG,"zero_limit_v":ZERO_LIMIT,"rows":rows,
        "prior_refusals_preserved":True,"actual_SSI2164_gain_qualified":False,"actual_jack_contacts_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
