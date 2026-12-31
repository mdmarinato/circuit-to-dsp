"""Fresh synthetic VCVS conditioning sweep; preserve CP459 refusal."""
import argparse,itertools,json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_output import GAIN,VARIANTS,LOADS,FREQS,LIMIT,deck
from scripts.spice_decks import ac_responses
PRIOR_SHA="db5aace1d161d2d02a85a8418543c4d9a651a25977fb8ccad61fddec1f483237"
GAINS=(1000.,10000.,100000.,1000000.,10000000.)

def compare():
    raw=(ROOT/"database/source-revision-audits/len-envelope2-output-459.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact previous refusal differs.")
    prior=json.loads(raw);cases=list(itertools.product(VARIANTS,LOADS,GAINS))
    decks={str(i):deck(*VARIANTS[name],load).replace(f"Ebench amp 0 plus minus {GAIN:.17g}",f"Ebench amp 0 plus minus {gain:.17g}") for i,(name,load,gain) in enumerate(cases)}
    actual=ac_responses(decks,FREQS,probes=("plus","minus","amp","output"));rows=[]
    for i,(name,load,gain) in enumerate(cases):
        r,c=VARIANTS[name];targets=[]
        for f in FREQS:
            plus=1/(1+2j*np.pi*f*r*c);minus=plus*gain/(gain+2);amp=2*minus
            targets.append((plus,minus,amp,amp/(1+51/load)))
        err=float(np.max(abs(np.asarray(actual[str(i)])-np.asarray(targets))))
        rows.append({"interpretation":name,"load_ohm":load,"synthetic_gain":gain,"max_complex_error":err,"pass":err<=LIMIT})
    if any(v["pass"] for v in rows if v["synthetic_gain"]==GAIN):raise ValueError("Original strict refusal not reproduced.")
    return {"scope":"synthetic_output_VCVS_numerical_conditioning_only","prior_refusal_sha256":PRIOR_SHA,
           "prior_refusals_reproduced":True,"limit":LIMIT,"frequencies_hz":FREQS,"rows":rows,
           "observations":len(rows)*len(FREQS)*4,"installed_parts_verified":False,"TL072_model_qualified":False,
           "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":print(json.dumps(compare(),sort_keys=True,separators=(",",":"),allow_nan=False))
