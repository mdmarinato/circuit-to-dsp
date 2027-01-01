"""Compare the two exact documented BMC080 bypass values, without selecting a fitted part."""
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
BRANCHES={"schematic":.1e-6,"prose_and_BOM":.01e-6}
DRIVES=((1.,0.),(0.,1.),(1.,-1.))
LOADS=((1000.,1000.),(1000.,10000.),(10000.,1000.))
FREQS=(20.,100.,1000.,1590.,5000.,10000.,40000.,100000.)
LIMIT=1e-9


def deck(branch,drive,loads):
    lines=[".netlist"]
    for side,rail,v,load in zip(("p","n"),(12.,-12.),drive,loads):
        lines.extend([f"V{side} ext{side} 0 DC {rail:.17g} AC {abs(v):.17g} {180 if v<0 else 0}",
                      f"R{side} ext{side} v{side} 10",f"Cbulk{side} v{side} 0 10u",
                      f"Cbypass{side} v{side} 0 {BRANCHES[branch]:.17g}",
                      f"Rload{side} v{side} 0 {load:.17g}"])
    return "\n".join(lines+[".end",""])


def reference(branch,drive,loads,hz):
    return np.array([v/(1+10/load+2j*np.pi*hz*10*(10e-6+BRANCHES[branch]))for v,load in zip(drive,loads)])


def measure():
    original=(ROOT/"database/source-revision-audits/bmc080-intake-758.json").read_bytes()
    if sha256(original).hexdigest()!=PRIOR:raise ValueError("Source differs")
    conflict=json.loads(original)["rail_bypass_source_conflict"]
    if (conflict["schematic_f_each"],conflict["prose_and_BOM_f_each"],conflict["actual_fitted_value"])!=(BRANCHES["schematic"],BRANCHES["prose_and_BOM"],None):
        raise ValueError("Documentary branch lost")
    configs=list(itertools.product(BRANCHES,DRIVES,LOADS))
    measured=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=("vp","vn"))
    rows=[]
    for i,(branch,drive,loads)in enumerate(configs):
        for freq,actual in zip(FREQS,measured[str(i)]):
            expected=reference(branch,drive,loads,freq);err=float(max(abs(np.asarray(actual)-expected)))
            rows.append({"source_branch":branch,"ripple_drive":drive,"hypothetical_loads_ohm":loads,
                         "frequency_hz":freq,"actual":[[z.real,z.imag]for z in actual],
                         "expected":[[z.real,z.imag]for z in expected],"max_error":err,"pass":err<=LIMIT})
    paired=[]
    for rowa,rowb in zip(rows[:len(rows)//2],rows[len(rows)//2:]):
        if any(rowa[k]!=rowb[k]for k in ("ripple_drive","hypothetical_loads_ohm","frequency_hz")):
            raise ValueError("Branch pairing differs")
        paired.append(float(max(abs(complex(*a)-complex(*b)) for a,b in zip(rowa["actual"],rowb["actual"]))))
    if max(paired)<=LIMIT:raise ValueError("Branch discrepancy not observable")
    return {"scope":"BMC080_both_documented_rail_bypass_values_with_ideal_imposed_loads",
            "source_sha256":PRIOR,"bypass_branches_f":BRANCHES,"actual_fitted_value_f":None,
            "limit":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "paired_branch_comparisons":len(paired),"max_paired_branch_response_difference":max(paired),
            "actual_supply_current_and_capacitor_ESR_qualified":False,"15v_not_tested":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
