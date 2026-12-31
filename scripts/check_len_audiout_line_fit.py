"""Disjoint measured finite terminal/differential/common-mode fit trials."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_balanced_load import loaded,FIXTURES,PROBES,vendor_deck,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly,source_review
from scripts.check_len_audiout_ideal import FRACTIONS,LOADS
from scripts.check_len_mixer2_signal_fit import fit,evaluate,ORDERS,LIMITS,IDLE_LIMIT,SCALE_HZ
from scripts.spice_decks import ac_responses

TRAIN=(25,95,420,780,1750,3200,6700,9600,13500,21000,27500,33500,39000)
HOLDOUT=(55,180,560,1230,2580,4730,11800,18700,29800,40000)
PORTS=("positive","negative","differential","common")


def expand(a):
    result=[]
    for j in (0,2):
        p=a[:,j];n=a[:,j+1]
        result.append(np.column_stack((p,n,p-n,(p+n)/2)))
    return result


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(FRACTIONS,range(2),(12,15),FIXTURES))
    decks={str(i):loaded(vendor_deck(m72,m74,(True,True),q,drv,LOADS[0],rail),fix)
           for i,(q,drv,rail,fix) in enumerate(cases)}
    tr=ac_responses(decks,TRAIN,probes=PROBES);ho=ac_responses(decks,HOLDOUT,probes=PROBES)
    rows=[];sources=[];idle=[]
    for i,(q,drv,rail,fix) in enumerate(cases):
        t=expand(np.asarray(tr[str(i)]));h=expand(np.asarray(ho[str(i)]))
        for j,side in enumerate(("left","right")):
            for port in range(4):
                train=t[j][:,port];hold=h[j][:,port]
                common={"pot_resistance_fractions":q,"driver":drv,"rail_v":rail,"load_fixture_ohm":fix,
                        "side":side,"port":PORTS[port]}
                if np.max(abs(train))<=IDLE_LIMIT:
                    peak=float(max(np.max(abs(train)),np.max(abs(hold))))
                    idle.append({**common,"max_idle_v":peak,"pass":peak<=IDLE_LIMIT});continue
                sources.append({**common,"training_AC_v":[[float(v.real),float(v.imag)] for v in train],
                                "holdout_AC_v":[[float(v.real),float(v.imag)] for v in hold]})
                for order in ORDERS:
                    f=fit(TRAIN,train,*order);row={**common,"order":order,"fit":f,"holdout_pass":False}
                    if f["status"]=="fit":
                        p=evaluate(f,HOLDOUT)
                        row["max_complex_error_v"]=float(np.max(abs(p-hold)))
                        if np.min(abs(hold))>1e-15 and np.min(abs(p))>1e-15:
                            ratio=p/hold;g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                            row.update(max_gain_error_db=g,max_phase_error_deg=ph,holdout_pass=g<=LIMITS[0] and ph<=LIMITS[1])
                        else:row["reason"]="Near-zero held-out path."
                    rows.append(row)
    return {"scope":"independent_translated_finite_balanced_line_terminal_differential_common_fits_only",
            "training_hz":TRAIN,"holdout_hz":HOLDOUT,"scale_hz":SCALE_HZ,"orders":ORDERS,
            "limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"basis_cases":len(cases),
            "actual_terminal_AC_observations":len(cases)*(len(TRAIN)+len(HOLDOUT))*len(PROBES),
            "source":sources,"idle":idle,"results":rows,"refitted":False,
            "actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
