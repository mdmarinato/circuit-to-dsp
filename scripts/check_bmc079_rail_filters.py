"""Visible positive/negative rail RC filters with imposed ideal receiver loads."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses

PRIOR="9a23ce592e861cd18729bf60e565345fab5f38993a86470712d8e389b5774d46"
RAILS=(12.,15.)
DRIVES=((1.,0.),(0.,1.),(1.,-1.))
LOADS=((1000.,1000.),(1000.,10000.),(10000.,1000.))
FREQS=(20,100,1000,1590,5000,10000,40000,100000)
CAPS=(10e-6,10e-9)
LIMIT=1e-9


def deck(rail,drive,loads,*,mutant=None):
    lines=[".netlist"]
    for side,v,src,load in zip(("p","n"),(rail,-rail),drive,loads):
        lines.extend([f"V{side} ext{side} 0 DC {v:.17g} AC {abs(src):.17g} {180 if src<0 else 0}",
                      f"R{side} ext{side} v{side} 10",f"Rload{side} v{side} 0 {load:.17g}"])
        for i,c in enumerate(CAPS):
            if mutant==("omit_bulk" if i==0 else "omit_bypass") and side=="n":
                continue
            lines.append(f"C{side}{i} v{side} 0 {c:.17g}")
    return "\n".join(lines+[".end",""])


def reference(drive,loads,hz):
    return np.asarray([v/(1+10/load+2j*np.pi*hz*10*sum(CAPS))for v,load in zip(drive,loads)])


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc079-visible-connectivity-755.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Source population review differs")
    conditions=list(itertools.product(RAILS,DRIVES,LOADS))
    actual=ac_responses({str(i):deck(*row)for i,row in enumerate(conditions)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(rail,drive,loads) in enumerate(conditions):
        for freq,values in zip(FREQS,actual[str(i)]):
            want=reference(drive,loads,freq)
            error=float(max(abs(np.asarray(values)-want)))
            rows.append({"rail_v":rail,"drive":drive,"hypothetical_grounded_loads_ohm":loads,
                         "frequency_hz":freq,"actual":[[v.real,v.imag]for v in values],
                         "expected":[[v.real,v.imag]for v in want],"error_v_per_v":error,"pass":error<=LIMIT})
    errors={}
    for mutant in ("omit_bulk","omit_bypass"):
        values=ac_responses({mutant:deck(12.,DRIVES[1],LOADS[0],mutant=mutant)},(1590,),probes=("vp","vn"))[mutant][0]
        errors[mutant]=float(max(abs(np.asarray(values)-reference(DRIVES[1],LOADS[0],1590))))
        if errors[mutant]<=LIMIT:raise ValueError("Missing capacitor escaped")
    return {"scope":"BMC079_both_visible_supply_RC_filters_ideal_AC_imposed_loads",
            "source_review_sha256":PRIOR,"capacitance_per_rail_f":sum(CAPS),"series_resistor_ohm":10,
            "limit_v_per_v":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "omission_errors":errors,"real_current_draw_and_regulator_impedance_qualified":False,
            "ground_fill_and_package_coupling_qualified":False,"actual_capacitor_ESR_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
