"""Original SSI2164 input resistor/snubber with explicit diagnostic terminations.

No SSI2164 input impedance or current-control behavior is substituted. Ideal
zero and two explicitly authored resistive terminations test only the exact
passive input subnetwork; zero termination is a conditional current port.
"""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_topology import measure as topology
from scripts.spice_decks import ac_responses
FREQS=(20,100,1000,10000,20000,100000,200000)
SOURCES=(0.,1000.)
TERMINATIONS=(0.,100.,1000.)
LIMIT=1e-10

def deck(source,load,wrong=False):
    return "\n".join([".netlist","Vdrive drv 0 AC 1",
        f"Rs drv input {source:.17g}" if source else "Vsrc drv input 0",
        "Rinput input node 49.9k","Vterm node term 0",f"Rterm term 0 {load:.17g}" if load else "Vzero term 0 0",
        "Vsnub node snub 0","Rsnub snub cap 220","Csnub cap 0 "+("120p" if wrong else "1.2n"),".end",""])

def reference(source,load,f):
    zc=220+1/(2j*np.pi*f*1.2e-9)
    if load==0:return 0j,0j,1/(source+49900),0j
    parallel=1/(1/load+1/zc);node=parallel/(source+49900+parallel)
    return node,node/(zc)*(zc-220),node/load,node/zc

def measure(directory):
    topology(directory);cases=list(itertools.product(SOURCES,TERMINATIONS))
    decks={str(i):deck(*v) for i,v in enumerate(cases)}
    decks["wrong_cap"]=deck(1000.,1000.,True)
    a=ac_responses(decks,FREQS,probes=("node","cap"),voltage_current_probes=("Vterm","Vsnub"))
    rows=[]
    for i,(source,load) in enumerate(cases):
        target=np.asarray([reference(source,load,f) for f in FREQS]);data=np.asarray(a[str(i)])
        err=float(np.max(abs(data-target)))
        rows.append({"source_ohm":source,"authored_termination_ohm":load,"max_absolute_error_mixed_SI":err,
                     "conditional_term_current_peak_per_v_A":float(np.max(abs(data[:,2]))),"pass":err<=LIMIT})
    neg=float(np.max(abs(np.asarray(a["wrong_cap"])-np.asarray([reference(1000.,1000.,f) for f in FREQS]))))
    return {"scope":"actual_isolated_original_SSI2164_input_resistor_and_RC_snubber_only",
            "frequencies_hz":FREQS,"rows":rows,"observations":len(rows)*len(FREQS)*4,
            "probe_units":["V","V","A","A"],"limit_each_SI_unit":LIMIT,"negative_control":{"wrong_cap_error":neg,"refused":neg>LIMIT},
            "actual_SSI2164_input_impedance_qualified":False,"actual_SSI2164_gain_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
