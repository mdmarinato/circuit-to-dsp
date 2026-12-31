"""Actual Vult JS/native separate 4/4 nominal-band candidate, not host."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_discrete import joint_source,render,verdict,N
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS,LIMITS,IDLE_LIMIT

FIT=ROOT/"database/source-revision-audits/len-mixer2-nominal-numerator-270.json"
FREQS=(110,460,975,2700,6800,16600,19800)
RATE=384000


def qualified_candidates():
    r=json.loads(FIT.read_text())
    if set(FREQS)&(set(r["training_hz"])|set(r["holdout_hz"])|set(r["independent_hz"])):raise ValueError("New actual grid overlaps fit evidence.")
    out={(v["rail_v"],tuple(v["pot_resistance_fractions"]),v["output1_patched"],v["driver"],v["port"]):v["fit"]
         for v in r["results"] if v["rate"]==RATE and v["numerator_order"]==4 and v["holdout"]["pass"] and v["independent"]["pass"]}
    if len(out)!=72:raise ValueError("Complete separate 4/4 candidate population missing.")
    return out


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Original source topology differs.")
    fits=qualified_candidates();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    actual=ac_responses({f"{i}-{drv}":vendor_deck(model,(True,)*6,patched,q,drv,rail)
                         for i,(rail,q,patched) in enumerate(cases) for drv in range(6)},FREQS,probes=("out1","out2"))
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/RATE,np.arange(N)));rows=[];hosts=[]
    for i,(rail,q,patched) in enumerate(cases):
        src=joint_source(fits,rail,q,patched,RATE);js,native=render(src,n=N)
        common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched}
        hosts.append({**common,"source_sha256":sha256(src.encode()).hexdigest(),"max_JS_native_impulse_v":float(np.max(abs(js-native))),
                      "JS_final64_v":float(np.max(abs(js[:,-64:,:]))),"native_final64_v":float(np.max(abs(native[:,-64:,:])))})
        for drv in range(6):
            ref=np.asarray(actual[f"{i}-{drv}"])
            for j,port in enumerate(("out1","out2")):
                active=(rail,q,patched,drv,port) in fits
                for k,hz in enumerate(FREQS):
                    rows.append({**common,"driver":drv,"port":port,"active":active,"hz":hz,
                        "JS":verdict(angle[k]@js[drv,:,j],ref[k,j],active),
                        "native":verdict(angle[k]@native[drv,:,j],ref[k,j],active)})
    return {"scope":"actual_separate_nominal_4_4_discrete_open_detector_only","rate":RATE,"frequency_hz":FREQS,
            "limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"fit_order":[4,4],"hosts":hosts,"observations":rows,
            "causal_host_qualified":False,"actual_detector_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
