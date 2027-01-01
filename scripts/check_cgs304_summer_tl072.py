"""Isolated standard summer candidate TL072-family gain and optional capacitor sensitivity."""
import argparse,itertools,json,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_cgs304_intake import pinned
from scripts.check_cgs304_summer_boundary import FREQS,CAPS,SOURCE_R,VECTORS,deck,reference
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

PREVIOUS_SHA="b91c11cc5c939ec45cff2991263351714ef6ca1c44b31835e162148dcf20216b"
DB_LIMIT=.1
PHASE_LIMIT=2.
NULL_LIMIT=1e-3

def translated(model,v,c,s):
    raw=deck(v,c,s)
    return raw.replace("Eamp out 0 0 sum 1000000","Vplus vp 0 12\nVminus vn 0 -12\nXamp 0 sum vp vn out TL072").replace(".end\n",model.strip()+"\n.end\n")

def measure(directory,tl072):
    pinned(directory)
    previous=(ROOT/"database/source-revision-audits/cgs304-summer-boundary-650.json").read_bytes()
    if sha256(previous).hexdigest()!=PREVIOUS_SHA:raise ValueError("Earlier standard first-stage reference differs")
    model=translate_linear_poly(model_bytes(tl072,TL072_SHA))
    cond=list(itertools.product(VECTORS,CAPS,SOURCE_R))
    variants={str(i):translated(model,v,c,s)for i,(v,c,s)in enumerate(cond)}
    if any("Xamp 0 sum vp vn out TL072" not in raw or "Eamp" in raw for raw in variants.values()):raise ValueError("Candidate TL072 was not injected")
    measured=ac_responses(variants,FREQS,probes=("out",));rows=[]
    for i,(v,c,s)in enumerate(cond):
        for f,z in zip(FREQS,measured[str(i)]):
            expect=reference(v,c,s,f)[0];actual=z[0]
            if expect==0:
                null=float(abs(actual));db=phase=None;ok=null<=NULL_LIMIT
            else:
                ratio=actual/expect;db=float(abs(20*np.log10(abs(ratio))));phase=float(abs(np.angle(ratio,deg=True)));null=None
                ok=db<=DB_LIMIT and phase<=PHASE_LIMIT
            rows.append({"forced_input_vector":v,"hypothetical_optional_cap_F":c,"hypothetical_source_resistance_ohm":s,
                         "frequency_Hz":f,"actual_complex_V_per_V":[actual.real,actual.imag],
                         "independent_finite_gain_V_per_V":[expect.real,expect.imag],"error_db":db,"error_deg":phase,
                         "null_error_V_per_V":null,"pass":ok})
    i0=cond.index((VECTORS[0],0.,0.));i1=cond.index((VECTORS[0],47e-12,0.))
    deltas=[abs(a[0]-b[0])for a,b in zip(measured[str(i0)],measured[str(i1)])]
    return {"scope":"generic_standard_summer_TL072_family_conditional_AC",
            "model_sha256":TL072_SHA,"prior_standard_receipt_sha256":PREVIOUS_SHA,
            "actual_optional_population":None,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "null_cases":sum(r["null_error_V_per_V"]is not None for r in rows),
            "null_passes":sum(r["null_error_V_per_V"]is not None and r["pass"]for r in rows),
            "limits":{"db":DB_LIMIT,"phase_deg":PHASE_LIMIT,"null_V_per_V":NULL_LIMIT},
            "rows":rows,"optional_cap_sensitivity_V_per_V":dict(zip(map(str,FREQS),deltas)),
            "actual_TL072_grade_and_optional_population_qualified":False,"manufacturer_drawing_redistributed":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
