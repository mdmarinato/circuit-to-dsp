"""Exact-source Attenuverter signal AC diagnostic with translated TL074 model.

The pinned original manufacturer PSpice POLY macro is separately attempted.
The two exact linear POLY record translations are not a substitute for
original execution. Ideal references and static jack/pot states only, five
independent signal op-amp instances. LED, shared package, physical and
reference regulation are not qualified.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_ideal_signal import deck,expected,source_review,audit,FREQS,FRACTIONS,POT,LOAD
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

GAIN_LIMIT_DB=.001
PHASE_LIMIT_DEG=.05
IDLE_LIMIT_V=1e-8
AMPLIFIERS={
 "EA1 a1 0 gain1 sum1a 1e8":"XA1 gain1 sum1a vplus vminus a1 TL074",
 "EB1 raw1 0 0 sum1b 1e8":"XB1 0 sum1b vplus vminus raw1 TL074",
 "EA2 a2 0 gain2 sum2a 1e8":"XA2 gain2 sum2a vplus vminus a2 TL074",
 "ED2 d2 0 0 sum2d 1e8":"XD2 0 sum2d vplus vminus d2 TL074",
 "EB2 raw2 0 0 sum2b 1e8":"XB2 0 sum2b vplus vminus raw2 TL074",
}


def vendor_deck(model,mask,fractions,driver,rail):
    if rail not in (12,15):raise ValueError("Explicit nominal or diagnostic rail required.")
    d=deck(mask,fractions,driver)
    for old,new in AMPLIFIERS.items():
        if d.count(old)!=1:raise ValueError("Ideal signal amplifier seam differs.")
        d=d.replace(old,new)
    d=d.replace(".netlist\n",f".netlist\nVP vplus 0 {rail}\nVN vminus 0 {-rail}\n",1)
    return d[:-5]+model.strip()+"\n.end\n"


def ideal_dc_raw(mask,fractions):
    j1,j3,j2=mask
    x1=0. if j1 else 5.
    x2=0. if j3 else x1
    g1,g2=(2-4*POT*f/(POT+33200) for f in fractions)
    r1=g1*x1;r2=g2*x2+(0 if j2 else r1*LOAD/(LOAD+51))
    return (r1,r2)


def measure(directory,model_path):
    source=source_review(directory);audit(source["ledger"])
    model=model_bytes(model_path,TL074_SHA)
    try:
        ac_responses({"original":vendor_deck(model,(True,True,True),FRACTIONS[0],1,15)},(1000,),probes=("out1","out2"))
        original_status="observed_not_independently_qualified"
    except ValueError:
        original_status="original_execution_refused"
    translated=translate_linear_poly(model)
    decks={};cases=[]
    for rail,mask,fractions,driver in itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS,(1,2)):
        k=f"{rail}-{''.join(str(int(x)) for x in mask)}-{fractions[0]}-{driver}"
        decks[k]=vendor_deck(translated,mask,fractions,driver,rail);cases.append((k,rail,mask,fractions,driver))
    obs=ac_responses(decks,FREQS,probes=("out1","out2"))
    rows=[]
    for k,rail,mask,fractions,driver in cases:
        theory=expected(mask,fractions,driver);actual=np.asarray(obs[k])
        dc=ideal_dc_raw(mask,fractions)
        for side in (0,1):
            row={"rail_v":rail,"mask":mask,"gain_fraction":fractions,"driver":driver,"output":side+1,
                 "ideal_DC_raw_v":dc[side],"ideal_DC_exceeds_rail":abs(dc[side])>rail,
                 "expected_AC_v":float(theory[side]),
                 "measured_AC_v":[[float(v.real),float(v.imag)] for v in actual[:,side]]}
            if abs(theory[side])<1e-12:
                idle=float(np.max(abs(actual[:,side])))
                row.update(active=False,max_idle_v=idle,matches_ideal=idle<=IDLE_LIMIT_V)
            else:
                ratio=actual[:,side]/theory[side]
                gain=float(np.max(abs(20*np.log10(abs(ratio)))))
                phase=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(active=True,max_gain_difference_db=gain,max_phase_difference_deg=phase,
                           matches_ideal=gain<=GAIN_LIMIT_DB and phase<=PHASE_LIMIT_DEG)
            rows.append(row)
    return {"scope":"translated_TL074_dual_attenuverter_fixed_signal_AC_only","source_coverage":source["coverage"],"original_vendor_status":original_status,
            "actual_vendor_model_qualified":False,"ideal_reference_v":[-5,5],"frequency_hz":FREQS,
            "gain_phase_limits":[GAIN_LIMIT_DB,PHASE_LIMIT_DEG],"idle_limit_v":IDLE_LIMIT_V,
            "basis_cases":len(cases),"AC_output_observations":len(cases)*len(FREQS)*2,
            "results":rows,"whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
