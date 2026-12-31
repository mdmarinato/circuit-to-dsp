"""Actual isolated output remote-feedback buffer; no JFET or actual input load."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_topology import measure as topology
from scripts.check_len_switches_finite_input import verdict,FREQS,LIMITS,IDLE
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
CASES=tuple(itertools.product(range(1,5),(0,10000),(10000,100000)))
def deck(model,source,load,feedback=True):
    rows=[".netlist","VP vp 0 12","VN vn 0 -12"]
    if source:rows.append(f"RS in plus {source}")
    rows += [f"XBUF {'plus' if source else 'in'} {'out' if feedback else 'raw'} vp vn raw TL074",
             "Rseries raw out 1k",f"Rload out 0 {load}"]
    return "\n".join(rows+[model.strip(),".end",""])
def measure(directory,model_path):
    r=topology(directory)
    if [v["output_buffer"] for v in r["channels"]]!=["U1A","U1D","U3A","U3D"]:raise ValueError("Original output buffers differ.")
    m=translate_linear_poly(model_bytes(model_path,TL074_SHA));decks={str(i):deck(m,s,l) for i,(_,s,l) in enumerate(CASES)}
    decks["wrong_feedback"]=deck(m,0,10000,False)
    actual=ac_responses(decks,FREQS,probes=("out","raw"))
    rows=[]
    for i,(ch,s,l) in enumerate(CASES):
        a=np.asarray(actual[str(i)]);targets=(1.,1.+1000/l);probes=[]
        for j,k in enumerate(("out","raw")):
            v=[verdict(x,targets[j]) for x in a[:,j]]
            probes.append({"node":k,"passed":sum(z["pass"] for z in v),"observed":len(v),
                "max_db":max(z["db"] for z in v),"max_deg":max(z["deg"] for z in v),"refused_hz":[f for f,z in zip(FREQS,v) if not z["pass"]],
                "actual_complex_v":[[float(z.real),float(z.imag)] for z in a[:,j]]})
        rows.append({"channel":ch,"explicit_source_ohm":s,"explicit_load_ohm":l,"probes":probes})
    wrong=np.asarray(actual["wrong_feedback"])
    control=[verdict(x,1.) for x in wrong[:,0]]
    return {"scope":"actual_isolated_translated_TL074_remote_feedback_output_only","model_sha256":TL074_SHA,
        "frequencies_hz":FREQS,"limits_db_deg":LIMITS,"rows":rows,"wrong_feedback_control":{"refused_points":sum(not v["pass"] for v in control),"observed":len(control)},
        "actual_JFET_source_qualified":False,"actual_shared_package_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
