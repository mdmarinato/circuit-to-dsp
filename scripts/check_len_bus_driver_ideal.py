"""Independent ideal signal diagnostic of exact Bus Driver fixed contacts.

Four separate post-resistor feedback paths, explicit external loads and
source impedance. An open bus is not driven: the observed voltage belongs
to the separately declared ground-referenced bench load. This is not an
actual switch model, TL074, Eurorack bus interaction or physical device.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_topology import measure as source_review,EXPECTED
from scripts.spice_decks import ac_responses

FREQS=(20,125,1000,5000,10000,20000,40000)
STATES=tuple(itertools.product((False,True),repeat=2))
SOURCE_OHMS=(0,1000)
LOADS=(10000,22000,47000,100000)
PROBES=("incv","ingate","cvfront","cvbusbuffer","gatefront","gatebusbuffer","buscv","busgate","raw1","raw2","raw3","raw4")
LIMIT=1e-6


def audit(ledger):
    if {v["ref"]:(v["value"],v["contacts"]) for v in ledger}!=EXPECTED:
        raise ValueError("Original complete topology differs.")


def signal_rows(mask,closed,driver,source_ohm,*,before=False,model=False,rail=12):
    if tuple(mask) not in STATES or any(type(v) is not bool for v in mask) or type(closed) is not bool or driver not in (0,1) or source_ohm not in SOURCE_OHMS or rail not in (12,15):
        raise ValueError("Require reviewed fixed bench states.")
    rows=[".netlist",f"VP vplus 0 {rail}",f"VN vminus 0 {-rail}",
          "R1 incv 0 1Meg","R2 ingate 0 1Meg"]
    for i,s in enumerate(("incv","ingate")):
        if mask[i] and source_ohm:
            rows.extend((f"Vinput{i} s{i} 0 AC {int(driver==i)}",f"Rsource{i} s{i} {s} {source_ohm}"))
        elif mask[i]:rows.append(f"Vinput{i} {s} 0 AC {int(driver==i)}")
        else:rows.append(f"Vnormal{i} {s} 0 0")
    for i,(source,node) in enumerate((("incv","cvfront"),("incv","cvbusbuffer"),("ingate","gatefront"),("ingate","gatebusbuffer")),1):
        sense=f"raw{i}" if before else node
        rows.append(f"XU{i} {source} {sense} vplus vminus raw{i} TL074" if model else f"EU{i} raw{i} 0 {source} {sense} 1e8")
        rows.append(f"R{i+2} raw{i} {node} 270")
    if closed:rows.extend(("VSWCV cvbusbuffer buscv 0","VSWGATE gatebusbuffer busgate 0"))
    rows.extend(f"RL{i} {node} 0 {load}" for i,(node,load) in enumerate(zip(("cvfront","buscv","gatefront","busgate"),LOADS),1))
    return rows


def deck(mask,closed,driver,source_ohm,*,before=False):
    return "\n".join([*signal_rows(mask,closed,driver,source_ohm,before=before),".end",""])


def expected(mask,closed,driver,source_ohm):
    incv,ingate=(float(mask[i] and driver==i)*1e6/(1e6+source_ohm) for i in (0,1))
    c=float(closed)
    return np.array([incv,ingate,incv,incv,ingate,ingate,incv*c,ingate*c,
                     incv*(1+270/LOADS[0]),incv*(1+c*270/LOADS[1]),
                     ingate*(1+270/LOADS[2]),ingate*(1+c*270/LOADS[3])])


def measure(directory):
    source=source_review(directory);audit(source["ledger"])
    cases=list(itertools.product(STATES,(False,True),(0,1),SOURCE_OHMS))
    variants={str(i):deck(mask,closed,driver,rs) for i,(mask,closed,driver,rs) in enumerate(cases)}
    # Wrong pre-resistor control changes the source graph, not the actual design.
    control=(True,True),True,0,1000
    variants["wrong_cv"]=deck(*control,before=True)
    variants["wrong_gate"]=deck((True,True),True,1,1000,before=True)
    actual=ac_responses(variants,FREQS,probes=PROBES);rows=[]
    for i,(mask,closed,driver,rs) in enumerate(cases):
        theory=expected(mask,closed,driver,rs);obs=np.asarray(actual[str(i)])
        err=float(np.max(abs(obs-theory[None,:])))
        rows.append({"jack_patched":mask,"switch_closed":closed,"driver":driver,"source_ohm":rs,
                     "expected_AC_v":theory.tolist(),"observed_AC_v":[[[float(v.real),float(v.imag)] for v in row] for row in obs],
                     "max_abs_error_v":err,"pass":err<=LIMIT,"bus_is_driven":closed})
    controls=[]
    for label,drv in (("wrong_cv",0),("wrong_gate",1)):
        actual_wrong=np.asarray(actual[label]);target=expected((True,True),True,drv,1000)
        indices=(2,6) if drv==0 else (4,7);err=float(np.max(abs(actual_wrong[:,indices]-target[np.array(indices)])))
        controls.append({"control":label,"max_output_error_v":err,"refused":err>LIMIT})
    return {"scope":"original_bus_driver_ideal_fixed_contact_signal_AC_only","source_coverage":source["coverage"],
            "frequency_hz":FREQS,"source_ohm":SOURCE_OHMS,"bench_load_ohm":LOADS,"probes":PROBES,"absolute_limit_v":LIMIT,
            "basis_cases":len(rows),"AC_probe_observations":len(rows)*len(FREQS)*len(PROBES),"passed":sum(v["pass"] for v in rows),
            "max_error_v":max(v["max_abs_error_v"] for v in rows),"results":rows,"negative_controls":controls,
            "open_bus_voltage_is_ground_referenced_bench_load_only":True,"bus_interaction_qualified":False,
            "actual_TL074_qualified":False,"actual_power_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),separators=(",",":"),allow_nan=False))
