"""Circuit-independent absolute/relative map minimax, no circuit refit."""
import argparse
import itertools
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_nominal_rate import candidates,expand,reconstruct,FIXTURES,FRACTIONS,LOADS,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly,PORTS,PROBES,evaluate,verdict
from scripts.spice_decks import ac_responses

RATES=(384000,768000,1536000,3072000)
UPPER=20000
FREQS=(85,390,1110,2690,4930,8410,12150,15800,18750,19970)


def ordinary(f,rate):return rate/math.pi*np.tan(np.pi*np.asarray(f)/rate)


def scales(rate):
    k=float(ordinary(UPPER,rate)/UPPER)
    lo=1/k;hi=1.
    for _ in range(56):
        c=(lo+hi)/2;f=rate/math.pi*math.acos(math.sqrt(c))
        if c*ordinary(UPPER,rate)-UPPER+c*ordinary(f,rate)-f>0:hi=c
        else:lo=c
    absolute=(lo+hi)/2
    # Relative frequency error c*map(f)/f - 1 is monotone; extrema
    # at f -> 0 and band edge are balanced without looking at a circuit.
    relative=2/(1+k)
    return {"ordinary":1.,"absolute_minimax":absolute,"relative_minimax":relative}


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(FRACTIONS,range(2),(12,15),FIXTURES))
    ref=ac_responses({str(i):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],r),fix)
                      for i,(q,d,r,fix) in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for rate in RATES:
        maps=scales(rate)
        for i,(q,d,rail,fix) in enumerate(cases):
            reference=expand(np.asarray(ref[str(i)]));side=("left","right")[d]
            candidates_by_map={}
            for name,c in maps.items():
                mapped=c*ordinary(FREQS,rate)
                if np.max(mapped)>40000:raise ValueError("Outside analog evidence.")
                diff=evaluate(fits[q,d,rail,fix,side,"differential"],mapped)
                common=evaluate(fits[q,d,rail,fix,side,"common"],mapped)
                candidates_by_map[name]=reconstruct(diff,common)
            for j in range(2):
                active=j==d
                for k,hz in enumerate(FREQS):
                    for p,port in enumerate(PORTS):
                        row={"rate":rate,"rail_v":rail,"driver":d,"side":j,"port":port,"active":active,
                             "pot_resistance_fractions":q,"load_fixture_ohm":fix,"hz":hz}
                        for name,v in candidates_by_map.items():
                            row[name]=verdict(v[k,p] if active else 0.,reference[j][k,p],active)
                        rows.append(row)
    return {"scope":"circuit_independent_frequency_minimax_actual_nominal_holdout_only","upper_hz":UPPER,
            "rates":RATES,"frequency_hz":FREQS,"scales":{str(r):scales(r) for r in RATES},
            "basis_cases":len(cases),"actual_terminal_AC_observations":len(cases)*len(FREQS)*len(PROBES),
            "rows":rows,"refit":False,"compiled_host_qualified":False,"actual_lm4808_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
