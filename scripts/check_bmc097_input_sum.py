"""Actual conditional ideal summing stage with separate DC and AC input paths."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses

PRIOR="cf7f4bdd3bdb6253df40ae3e525525b2b0e92e7a582a522d91bb05ab87202aad"
DRIVES=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.),(1.,-.5,.25),(1.,-1.,0.))
SOURCES=((0.,0.,0.),(1000.,1000.,1000.),(1000.,10000.,100.))
FREQS=(1,5,10,20,100,1000,10000,20000)
A=1e6
LIMIT=1e-5
PROBES=("sum","minus")


def deck(drive,rs,*,mutant=False):
    lines=[".netlist"]
    for i,(v,r)in enumerate(zip(drive,rs)):
        lines += [f"Vstim{i} stim{i} 0 AC {abs(v):.17g} {180 if v<0 else 0}",
                  segment(f"source{i}",f"stim{i}",f"jack{i}",r)]
        if i==2 and not mutant:
            lines += ["Ccouple jack2 acnode .1u","Rin2 acnode minus 100k"]
        else:lines += [f"Rin{i} jack{i} minus 100k"]
    return "\n".join(lines+["Rfb sum minus 100k",f"Esum sum 0 0 minus {A:.17g}",".end",""])


def reference(drive,rs,hz):
    return -100000*(drive[0]/(100000+rs[0])+drive[1]/(100000+rs[1])+
                    drive[2]/(100000+rs[2]+1/(2j*np.pi*hz*.1e-6)))


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc097-intake-723.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact source review differs")
    conditions=list(itertools.product(DRIVES,SOURCES))
    all_values=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(drive,rs)in enumerate(conditions):
        for hz,actual in zip(FREQS,all_values[str(i)]):
            want=reference(drive,rs,hz)
            err=max(abs(actual[0]-want),abs(actual[1]))
            rows.append({"drive":drive,"source_resistance_ohm":rs,"frequency_hz":hz,
                         "actual_sum":[actual[0].real,actual[0].imag],
                         "actual_virtual_ground":[actual[1].real,actual[1].imag],
                         "expected":[want.real,want.imag],"max_error":float(err),"pass":err<=LIMIT})
    a=ac_responses({"wrong":deck((0.,0.,1.),SOURCES[0],mutant=True)},(5,),probes=PROBES)["wrong"][0][0]
    negative=abs(a-reference((0.,0.,1.),SOURCES[0],5))
    if negative<=LIMIT:raise ValueError("Missing AC coupling escaped")
    return {"scope":"BMC097_visible_input_inverting_sum_conditional_ideal_AC",
            "prior_receipt_sha256":PRIOR,"hypothetical_gain":A,"limit":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"missing_AC_cap_error":float(negative),
            "actual_opamp_and_rectifier_loading_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
