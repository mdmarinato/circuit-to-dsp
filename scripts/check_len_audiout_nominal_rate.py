"""Actual independent line reference versus mathematical coherent nominal maps."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_coherent_fit import candidates,expand,reconstruct,FIXTURES,FRACTIONS,LOADS,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_audiout_line_fit import PORTS,TRAIN,HOLDOUT
from scripts.check_len_mixer2_signal_fit import evaluate
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

RATES=(384000,768000,1536000,3072000,6144000)
FREQS=(65,345,830,1810,4370,7330,10900,16100,19400,20000)
PROBES=("lpos","lneg","rpos","rneg")


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    if set(FREQS)&(set(TRAIN)|set(HOLDOUT)):raise ValueError("Independent grid overlaps fit.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(FRACTIONS,range(2),(12,15),FIXTURES))
    ref=ac_responses({str(i):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],r),fix)
                      for i,(q,d,r,fix) in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(q,d,rail,fix) in enumerate(cases):
        reference=expand(np.asarray(ref[str(i)]))
        for rate in RATES:
            mapped=rate/np.pi*np.tan(np.pi*np.asarray(FREQS)/rate)
            if np.max(mapped)>40000:raise ValueError("Outside frozen analog evidence.")
            side=("left","right")[d]
            diff=evaluate(fits[q,d,rail,fix,side,"differential"],mapped)
            common=evaluate(fits[q,d,rail,fix,side,"common"],mapped)
            coherent=reconstruct(diff,common)
            for j in range(2):
                active=j==d
                for k,hz in enumerate(FREQS):
                    for p,port in enumerate(PORTS):
                        value=coherent[k,p] if active else 0.
                        rows.append({"rate":rate,"rail_v":rail,"driver":d,"side":j,"port":port,"active":active,
                                     "pot_resistance_fractions":q,"load_fixture_ohm":fix,"hz":hz,
                                     "mapped_hz":float(mapped[k]),**verdict(value,reference[j][k,p],active)})
    return {"scope":"actual_independent_nominal_reference_vs_mathematical_frozen_coherent_maps_only",
            "rates":RATES,"frequency_hz":FREQS,"basis_cases":len(cases),"actual_terminal_AC_observations":len(cases)*len(FREQS)*len(PROBES),
            "rows":rows,"refit":False,"real_resampling_qualified":False,
            "actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
