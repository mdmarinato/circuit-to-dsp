"""Circuit-independent minimax frequency-warp candidate; analog-only diagnostic.

Choose the single bilinear scale from the stated 0..20 kHz frequency domain
and internal sample rate, not a circuit response or failed phase value.
No fit changes, no threshold changes, no compiled-host claim.
"""
import argparse
import itertools
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_host import (BASE,FACTOR,source_review,audit,qualified_fits,translate_linear_poly,
    model_bytes,TL074_SHA,vendor_deck,ac_responses,LIMITS,IDLE_LIMIT,FRACTIONS)
from scripts.check_len_attenuverter_signal_fit import evaluate

RATE=BASE*FACTOR
UPPER=20000
HOLDOUT=(75,375,825,2250,6250,11250,17250,19750)
CONTROLS=(1000,15000,20000)
FREQS=tuple(sorted(HOLDOUT+CONTROLS))


def ordinary(f):
    return RATE/math.pi*math.tan(math.pi*f/RATE)


def minimax():
    # The slope c sec^2(pi f/RATE) rises monotonically; the only
    # interior extremum of c*ordinary(f)-f is its minimum.
    lo=UPPER/ordinary(UPPER);hi=1.
    def stationary(c):return RATE/math.pi*math.acos(math.sqrt(c))
    for _ in range(56):
        c=(lo+hi)/2;f=stationary(c)
        if c*ordinary(UPPER)-UPPER+c*ordinary(f)-f>0:hi=c
        else:lo=c
    c=(lo+hi)/2;f=stationary(c)
    return c,f,c*ordinary(UPPER)-UPPER,c*ordinary(f)-f


def predict(fits,rail,mask,q,driver,freqs):
    j1,j3,j2=mask;a=bool(j1 and driver==1);b=bool(driver==2) if j3 else a
    p=np.zeros((len(freqs),2),complex)
    for side,enabled in ((1,a),(2,b)):
        if enabled:
            for out in (1,2):
                key=(rail,q,j2,side,out)
                if key in fits:p[:,out-1]+=evaluate(fits[key],freqs)
    return p


def compare(p,r):
    if abs(p)<1e-15 or abs(r)<1e-15:return {"pass":False,"reason":"near-zero ratio"}
    z=p/r;g=float(abs(20*np.log10(abs(z))));ph=float(abs(np.angle(z,deg=True)))
    return {"db":g,"deg":ph,"pass":g<=LIMITS[0] and ph<=LIMITS[1]}


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    c,f0,upper_err,min_err=minimax();plain=[ordinary(f) for f in FREQS];candidate=[c*v for v in plain]
    cases=list(itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS,(1,2)))
    grid=sorted(set(FREQS));ref=ac_responses({str(i):vendor_deck(model,mask,q,driver,rail)
           for i,(rail,mask,q,driver) in enumerate(cases)},grid,probes=("out1","out2"))
    rows=[]
    for i,(rail,mask,q,driver) in enumerate(cases):
        target=np.asarray(ref[str(i)]);p=predict(fits,rail,mask,q,driver,plain);k=predict(fits,rail,mask,q,driver,candidate)
        for out in (0,1):
            active=np.max(abs(p[:,out]))>IDLE_LIMIT
            for j,hz in enumerate(FREQS):
                row={"rail_v":rail,"mask":mask,"gain_fraction":q,"driver":driver,"output":out+1,"nominal_hz":hz,
                     "set":"holdout" if hz in HOLDOUT else "control","active":bool(active)}
                r=target[j,out]
                if active:row.update(ordinary=compare(p[j,out],r),minimax=compare(k[j,out],r))
                else:row.update(ordinary={"pass":bool(abs(p[j,out])<=IDLE_LIMIT and abs(r)<=IDLE_LIMIT)},
                                minimax={"pass":bool(abs(k[j,out])<=IDLE_LIMIT and abs(r)<=IDLE_LIMIT)})
                rows.append(row)
    return {"scope":"analog_frozen_fit_frequency_mapping_diagnostic_not_compiled","base_rate":BASE,"factor":FACTOR,"upper_hz":UPPER,
            "scale":c,"stationary_hz":f0,"upper_error_hz":upper_err,"minimum_error_hz":min_err,
            "holdout_hz":HOLDOUT,"control_hz":CONTROLS,"nominal_hz":FREQS,"ordinary_mapped_hz":plain,"minimax_mapped_hz":candidate,
            "limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"observations":rows,"frozen_fit":True,
            "whole_circuit_DSP_qualified":False,"compiled_host_qualified":False,"actual_reference_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
