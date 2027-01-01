"""Visible AC-coupled input stage with both documented feedback capacitor values."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses

PRIOR="59e2e49763586b3e34cfdcef801b55bfcaa03c0298aef8cf992474368a3a2689"
CAPS=(100e-12,470e-12)
FRACTIONS=(0.,.05,.1,.25,.5,.75,.9,.99,1.)
SOURCE_R=(0.,1000.)
FREQS=(5,20,100,1000,5000,10000,20000,40000)
AMPLITUDE=.001
A=1e6
LIMIT=1e-5
PROBES=("out","minus")


def deck(cap,f,rs,*,mutant=False):
    if f==0:raise ValueError("Grounded ideal inverting input has no determined feedback output")
    lines=[".netlist",f"Vinput src 0 AC {AMPLITUDE:.17g}",segment("source","src","jack",rs),
           "Ccouple jack top .1u",segment("upper","top","minus",100000*(1-f)),
           segment("lower","minus","0",100000*f),"Rfeedback out minus 470k",
           f"Cfeedback out minus {(470e-12 if mutant else cap):.17g}",f"Eamp out 0 0 minus {A:.17g}"]
    return "\n".join(lines+[".end",""])


def reference(cap,f,rs,hz):
    if f==0:raise ValueError("Undetermined ideal feedback output")
    zf=1/(1/470000+2j*np.pi*hz*cap)
    zi=rs+100000*(1-f)+1/(2j*np.pi*hz*.1e-6)
    return -AMPLITUDE*zf/zi


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-intake-735.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact source review differs")
    conditions=list(itertools.product(CAPS,[f for f in FRACTIONS if f>0],SOURCE_R))
    res=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(cap,f,rs)in enumerate(conditions):
        for hz,actual in zip(FREQS,res[str(i)]):
            want=reference(cap,f,rs,hz)
            err=max(abs(actual[0]-want),abs(actual[1]))
            rows.append({"feedback_cap_f":cap,"fraction":f,"source_resistance_ohm":rs,"frequency_hz":hz,
                         "actual_out":[actual[0].real,actual[0].imag],"actual_minus":[actual[1].real,actual[1].imag],
                         "expected":[want.real,want.imag],"max_error_v":float(err),
                         "within_hypothetical_10v_guard":abs(want)<10,"pass":err<=LIMIT and abs(want)<10})
    mutant=ac_responses({"wrong":deck(CAPS[0],.75,1000.,mutant=True)},(20000,),probes=PROBES)["wrong"][0][0]
    negative=float(abs(mutant-reference(CAPS[0],.75,1000.,20000)))
    if negative<=LIMIT:raise ValueError("Feedback capacitor variant indistinguishable")
    return {"scope":"BMC075_visible_input_stage_two_documentary_feedback_cap_branches",
            "prior_receipt_sha256":PRIOR,"caps_f":CAPS,"actual_fitted_cap_f":None,
            "hypothetical_amplifier_gain":A,"forced_small_signal_v":AMPLITUDE,"limit_v":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "grounded_wiper_endpoint_refused":len(CAPS)*len(SOURCE_R)*len(FREQS),
            "alternate_cap_response_difference_v":negative,"actual_taper_and_device_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
