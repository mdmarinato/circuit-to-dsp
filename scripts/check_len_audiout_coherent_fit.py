"""Frozen differential/common fit reconstruction of balanced terminal outputs."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_line_fit import expand,TRAIN,HOLDOUT,PORTS,FIXTURES,FRACTIONS,LOADS,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_mixer2_signal_fit import evaluate
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

FIT=ROOT/"database/source-revision-audits/len-audiout-line-fit-288.json"
FREQS=(42,220,610,1420,2890,5170,8900,12600,16900,19300,23700,38300)
PROBES=("lpos","lneg","rpos","rneg")


def candidates():
    r=json.loads(FIT.read_text())
    if set(FREQS)&(set(TRAIN)|set(HOLDOUT)):raise ValueError("Require new holdout.")
    out={}
    for row in r["results"]:
        port=row["port"];order=(4,5) if port=="common" else (3,4)
        if tuple(row["order"])!=order or not row["holdout_pass"]:continue
        key=(tuple(row["pot_resistance_fractions"]),row["driver"],row["rail_v"],tuple(row["load_fixture_ohm"]),row["side"],port)
        if key in out:raise ValueError("Duplicate frozen fit.")
        out[key]=row["fit"]
    if len(out)!=128:raise ValueError("Missing complete frozen fit population.")
    return out


def reconstruct(d,c):
    return np.column_stack((c+d/2,c-d/2,d,c))


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Source ledger differs.")
    m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    fits=candidates()
    cases=list(itertools.product(FRACTIONS,range(2),(12,15),FIXTURES))
    decks={str(i):loaded(vendor_deck(m72,m74,(True,True),q,drv,LOADS[0],rail),fix)
           for i,(q,drv,rail,fix) in enumerate(cases)}
    actual=ac_responses(decks,FREQS,probes=PROBES)
    rows=[]
    for i,(q,drv,rail,fix) in enumerate(cases):
        ref=expand(np.asarray(actual[str(i)]))
        for j,side in enumerate(("left","right")):
            active=drv==j
            if active:
                v={port:evaluate(fits[(q,drv,rail,fix,side,port)],FREQS) for port in PORTS}
                ordinary=np.column_stack((v["positive"],v["negative"],v["positive"]-v["negative"],(v["positive"]+v["negative"])/2))
                coherent=reconstruct(v["differential"],v["common"])
            else:ordinary=coherent=np.zeros((len(FREQS),4))
            for k,f in enumerate(FREQS):
                for p,port in enumerate(PORTS):
                    rows.append({"pot_resistance_fractions":q,"driver":drv,"rail_v":rail,"load_fixture_ohm":fix,
                                 "side":side,"port":port,"active":active,"hz":f,
                                 "independent_terminals":verdict(ordinary[k,p],ref[j][k,p],active),
                                 "coherent_diff_common":verdict(coherent[k,p],ref[j][k,p],active)})
    return {"scope":"frozen_coherent_balanced_terminal_reconstruction_actual_translated_line_holdout_only",
            "frequency_hz":FREQS,"differential_order":[3,4],"common_order":[4,5],"independent_terminal_order":[3,4],
            "basis_cases":len(cases),"actual_terminal_AC_observations":len(cases)*len(FREQS)*len(PROBES),
            "rows":rows,"refit":False,"actual_lm4808_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
