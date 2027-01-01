"""Coupled bias network and separate input/resonance paths with forced base loads."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses

PRIOR="eacc80c624d06c63cdc3652579d7ebcca868925e9df9b66cf7a8073485ee3ec1"
DRIVES=((1.,0.),(0.,1.),(1.,-1.),(1.,1.))
FRACTIONS=(0.,.25,1.)
LOADS=((100000.,100000.),(10000.,100000.),(100000.,10000.))
FREQS=(1,5,20,100,1000,10000,20000,40000)
LIMIT=1e-9


def deck(drive,f,loads,*,mutant=False):
    lines=[".netlist","Vrail vp 0 DC 12"]
    for side,value,series,load in zip(("l","r"),drive,(100000.,6800+50000*f),loads):
        lines.extend([f"V{side} v{side} 0 AC {abs(value):.17g} {180 if value<0 else 0}",
                      f"Rpath{side} v{side} cap{side} {series:.17g}",
                      f"Cpath{side} cap{side} base{side} 10u",
                      f"Rtop{side} vp base{side} 10k",f"Rload{side} base{side} 0 {load:.17g}",
                      f"Rbottom{side} base{side} bias 1k"])
    lines.append("Rbias bias 0 2.2k")
    if not mutant:lines.append("Cbias bias 0 10u")
    return "\n".join(lines+[".end",""])


def reference(drive,f,loads,hz):
    y=[1/(r+1/(2j*np.pi*hz*10e-6))for r in (100000.,6800+50000*f)]
    shunts=[1/10000+1/load for load in loads]
    g=1/1000.; b=1/2200+2j*np.pi*hz*10e-6
    m=np.array([[y[0]+shunts[0]+g,0,-g],[0,y[1]+shunts[1]+g,-g],[-g,-g,b+2*g]],dtype=complex)
    return np.linalg.solve(m,np.array([drive[0]*y[0],drive[1]*y[1],0.]))


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc080-intake-758.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Source differs")
    conditions=list(itertools.product(DRIVES,FRACTIONS,LOADS))
    a=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=("basel","baser","bias"))
    rows=[]
    for i,(drive,f,loads) in enumerate(conditions):
        for hz,actual in zip(FREQS,a[str(i)]):
            expected=reference(drive,f,loads,hz)
            err=float(max(abs(np.asarray(actual)-expected)))
            rows.append({"drive":drive,"resonance_electrical_fraction":f,"hypothetical_base_loads_ohm":loads,
                         "frequency_hz":hz,"actual":[[z.real,z.imag]for z in actual],
                         "expected":[[z.real,z.imag]for z in expected],"max_error":err,"pass":err<=LIMIT})
    mutant=ac_responses({"missing":deck(DRIVES[1],.25,LOADS[0],mutant=True)},(100,),probes=("basel","baser","bias"))["missing"][0]
    error=float(max(abs(np.asarray(mutant)-reference(DRIVES[1],.25,LOADS[0],100))))
    if error<=LIMIT:raise ValueError("Omitted shared bias bypass escaped")
    return {"scope":"BMC080_visible_input_and_resonance_AC_paths_shared_bias_node_forced_base_loads",
            "source_sha256":PRIOR,"limit":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "missing_bias_capacitor_mutant_error":error,"actual_BJT_input_impedance_and_resonance_loop_qualified":False,
            "actual_pot_taper_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
