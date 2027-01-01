"""Four cross-capacitor ladder with explicitly imposed differential resistances.

Each diode is replaced by an independently specified positive small-signal
resistance, not a fitted diode law or a physically attained current bias.
"""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_bmc080_linearized_ladder import reference as parent_reference

PRIOR="f57e8c66a23e5579dc0986d178d0fc6ebef849ab99f23b522f91dd54ae8389f3"
RESISTANCE_PAIRS=((100.,100.),(1000.,1000.),(10000.,10000.),(1000.,1200.),(1200.,1000.))
DRIVES=((1.,-1.),(1.,1.),(1.,0.),(0.,1.))
LOADS=(10000.,100000.)
FREQS=(10,20,100,500,1000,5000,10000,20000)
PROBES=tuple(f"{side}{j}"for side in ("l","r")for j in range(1,5))
LIMIT=1e-9
CAP=.01e-6


def deck(resistances,drives,load,*,mutant=False,cap=CAP):
    lines=[".netlist"]
    for side,r,drive in zip(("l","r"),resistances,drives):
        v=f"v{side}"
        lines.append(f"V{side} {v} 0 AC {abs(drive):.17g} {180 if drive<0 else 0}")
        path=["0",f"{side}pre1",f"{side}pre2",*[f"{side}{j}"for j in range(1,5)],v]
        for i,(a,b)in enumerate(zip(path,path[1:]),1):
            lines.append(f"R{side}{i} {a} {b} {r:.17g}")
        # Independent hypothetical loads isolate the ladder from the active readout.
        lines.append(f"Rload{side} {side}1 0 {load:.17g}")
    for j in range(1,5):
        if mutant and j==4:continue
        lines.append(f"Ccross{j} l{j} r{j} {cap:.17g}")
    return "\n".join(lines+[".end",""])


def reference(resistances,drives,load,hz):
    # Eliminate the three series upper resistors analytically; the SPICE
    # benchmark retains all fourteen separate devices. The eight cross-cap
    # nodes are coupled via four imaginary admittances.
    m=np.zeros((8,8),complex);b=np.zeros(8,complex)
    for k,(r,drive)in enumerate(zip(resistances,drives)):
        off=4*k;g=1/r
        m[off,off]+=g/3+1/load
        for j in range(off,off+3):
            m[j,j]+=g;m[j+1,j+1]+=g;m[j,j+1]-=g;m[j+1,j]-=g
        m[off+3,off+3]+=g;b[off+3]+=g*drive
    yc=2j*np.pi*hz*CAP
    for i in range(4):
        j=i+4
        m[i,i]+=yc;m[j,j]+=yc;m[i,j]-=yc;m[j,i]-=yc
    return np.linalg.solve(m,b)


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc115-visible-roles-1064.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Complete visible source review differs")
    configs=list(itertools.product(RESISTANCE_PAIRS,DRIVES,LOADS))
    actual=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(res,drive,load) in enumerate(configs):
        for hz,values in zip(FREQS,actual[str(i)]):
            want=reference(res,drive,load,hz)
            error=float(max(abs(np.asarray(values)-want)))
            rows.append({"imposed_diode_incremental_resistance_ohm":res,"forced_collector_drive":drive,
                         "hypothetical_top_load_ohm":load,"frequency_hz":hz,"actual":[[z.real,z.imag]for z in values],
                         "expected":[[z.real,z.imag]for z in want],"max_error":error,"pass":error<=LIMIT})
    a=ac_responses({"mutant":deck((1000.,1000.),DRIVES[0],10000.,mutant=True)},(1000,),probes=PROBES)["mutant"][0]
    error=float(max(abs(np.asarray(a)-reference((1000.,1000.),DRIVES[0],10000.,1000))))
    if error<=LIMIT:raise ValueError("Missing fourth cross capacitor escaped")
    parent=ac_responses({"parent":deck((1000.,1000.),DRIVES[0],10000.,cap=.1e-6)},(1000,),probes=PROBES)["parent"][0]
    parent_error=float(max(abs(np.asarray(parent)-reference((1000.,1000.),DRIVES[0],10000.,1000))))
    scale_error=max(float(max(abs(reference(r,d,l,hz)-parent_reference(r,d,l,hz/10))))for r,d,l in configs for hz in FREQS)
    return {"source_cap_f":CAP,"parent_cap_f":.1e-6,"parent_same_frequency_mutant_error":parent_error,"parent_tenth_frequency_relation_error":scale_error,"scope":"BMC115_all_four_cross_capacitors_with_fourteen_independent_imposed_linear_diode_resistances",
            "visible_source_review_sha256":PRIOR,"limit":LIMIT,"probes":PROBES,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"omitted_fourth_cap_mutant_error":error,
            "actual_diode_bias_current_and_resistance_qualified":False,"actual_resonance_loop_and_transistors_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
