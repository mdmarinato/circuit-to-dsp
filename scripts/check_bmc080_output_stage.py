"""AC-coupled differential readout under explicit source/load impedances, no physical TL071."""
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
SOURCES=((0.,0.),(100.,100.),(100.,1000.),(1000.,100.))
LOADS=(1000.,10000.,100000.)
FREQS=(1,5,20,100,1000,10000,20000,40000)
A=1e8
LIMIT=1e-7


def deck(drive,sources,load,*,mutant=False):
    lines=[".netlist"]
    for s,v,r in zip(("m","p"),drive,sources):
        lines.append(f"V{s} v{s} 0 AC {abs(v):.17g} {180 if v<0 else 0}")
        node="v"+s
        if r:
            lines.append(f"Rsrc{s} {node} s{s} {r:.17g}")
            node="s"+s
        lines.append(f"C{s} {node} c{s} 10u")
        lines.append(f"Rin{s} c{s} in{s} 10k")
    return "\n".join(lines+["Rfeedback raw inm "+("47k"if mutant else"470k"),
                             "Rpositive inp 0 470k",f"Eamp raw 0 inp inm {A:.17g}",
                             "Rout raw out 1k",f"Rload out 0 {load:.17g}",".end",""])


def reference(drive,sources,load,hz):
    zm,zp=[10000+r+1/(2j*np.pi*hz*10e-6)for r in sources]
    rf=470000.
    positive=drive[1]*rf/(zp+rf)
    raw=A*(positive-drive[0]*rf/(zm+rf))/(1+A*zm/(rf+zm))
    return np.array([positive,raw,raw*load/(1000+load)])


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc080-intake-758.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Source intake differs")
    conditions=list(itertools.product(DRIVES,SOURCES,LOADS))
    obs=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=("inp","raw","out"))
    rows=[]
    for i,(drive,sources,load) in enumerate(conditions):
        for freq,actual in zip(FREQS,obs[str(i)]):
            expected=reference(drive,sources,load,freq)
            error=float(max(abs(np.asarray(actual)-expected)))
            rows.append({"drive":drive,"forced_source_ohms":sources,"hypothetical_output_load_ohm":load,
                         "frequency_hz":freq,"actual":[[z.real,z.imag]for z in actual],
                         "expected":[[z.real,z.imag]for z in expected],"max_error":error,"pass":error<=LIMIT})
    a=ac_responses({"mutant":deck(DRIVES[2],SOURCES[0],10000.,mutant=True)},(1000,),probes=("inp","raw","out"))["mutant"][0]
    mutant=float(max(abs(np.asarray(a)-reference(DRIVES[2],SOURCES[0],10000.,1000))))
    if mutant<=LIMIT:raise ValueError("Wrong readout feedback resistor escaped")
    return {"scope":"BMC080_visible_AC_coupled_differential_readout_finite_ideal_gain_and_explicit_terminal_loads",
            "source_sha256":PRIOR,"imposed_ideal_open_loop_gain":A,"voltage_gain_limit":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"wrong_feedback_resistor_error":mutant,
            "actual_TL071_saturation_bandwidth_and_output_impedance_qualified":False,
            "actual_ladder_and_resonance_feedback_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
