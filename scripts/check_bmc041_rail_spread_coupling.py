"""Original filtered rail, loaded spread divider and ideal four-output AC coupling."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_four_outputs import deck as signal_deck, reference as signal_ref,A,LOAD_CASES
from scripts.spice_decks import ac_responses
PRIOR="2df29baa18a9ed7d49adc39713799467ba447b0d2549d78f7ac059a4250be6d9"
FRACTIONS=((0.,0.),(.1,.5),(.25,.25),(.5,.75),(1.,1.))
DRIVES=((1.,0.),(0.,1.),(1.,-1.))
FREQS=(20,100,1000,1590,5000,10000,40000,100000)
RAIL_LOADS=(10000.,1000.)
PROBES=("rail","vn","spreadw","outp1","outp2","outm1","outm2")
LIMIT=1e-7

def deck(f,drive,rail_load,*,mutant=False):
    rs,loads=LOAD_CASES[1]
    lines=signal_deck(12.,f,(0.,0.),rs,loads)
    result=[".netlist"]
    for side,ext,node,dc,src in (("p","extp","rail",12.,drive[0]),("n","extn","vn",-12.,drive[1])):
        result.extend([f"V{side} {ext} 0 DC {dc} AC {abs(src)} {180 if src<0 else 0}",
                       f"Rfilter{side} {ext} {node} 10",f"Rload{side} {node} 0 {rail_load}",f"Cbulk{side} {node} 0 10u"])
        for i in range(3):
            if not (mutant and side=="p" and i==2):result.append(f"Cbypass{side}{i} {node} 0 10n")
    result.extend(line for line in lines[2:-2])
    return "\n".join([*result,".end",""])

def reference(f,drive,rail_load,hz):
    rs,loads=LOAD_CASES[1]
    coeff,_=signal_ref(1.,f,(0.,0.),rs,loads)
    w1=coeff[0];z=-coeff[2]/A;fs=f[0]
    # Source loading is the actual ideal-input pot/summing network.
    conductance=(1-w1)/(100000*(1-fs)) if fs<1 else (2-z)/100000
    common=1+10/rail_load+2j*np.pi*hz*10*(10e-6+3e-8)
    vp=drive[0]/(common+10*conductance);vn=drive[1]/common
    return np.asarray([vp,vn,vp*w1,*[vp*x for x in coeff[-4:]]])

def measure():
    raw=(ROOT/"database/source-revision-audits/bmc041-visible-connectivity-791.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Original population differs")
    source=json.loads(raw);caps=source["capacitors"]
    if sum(x[1]for x in caps if x[2]=="vp" or x[3]=="vp")!=10e-6+3e-8:raise ValueError("Rail parts differ")
    profiles=list(itertools.product(FRACTIONS,DRIVES,RAIL_LOADS))
    actual=ac_responses({str(i):deck(*r)for i,r in enumerate(profiles)},FREQS,probes=PROBES)
    rows=[]
    for i,(f,drive,load) in enumerate(profiles):
        for hz,a in zip(FREQS,actual[str(i)]):
            want=reference(f,drive,load,hz);err=float(max(abs(np.asarray(a)-want)))
            rows.append({"electrical_fractions":f,"external_ripple_v":drive,"imposed_rail_load_each_ohm":load,"frequency_hz":hz,
                         "actual":[[x.real,x.imag]for x in a],"expected":[[x.real,x.imag]for x in want],
                         "max_error_v_per_v":err,"pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(FRACTIONS[2],DRIVES[0],RAIL_LOADS[0],mutant=True)},(1590,),probes=PROBES)["wrong"][0]
    err=float(max(abs(np.asarray(wrong)-reference(FRACTIONS[2],DRIVES[0],RAIL_LOADS[0],1590))))
    if err<=LIMIT:raise ValueError("Missing third bypass escaped")
    return {"scope":"BMC041_source_rail_RC_and_loaded_SPREAD_control_to_four_ideal_outputs_AC",
            "source_review_sha256":PRIOR,"probes":PROBES,"limit_v_per_v":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"omitted_positive_bypass_error_v_per_v":err,
            "positive_supply_to_SPREAD_included":True,"negative_rail_to_signal_in_ideal_VCVS_only":True,
            "actual_device_PSRR_current_draw_and_ESR_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
