"""Actual finite translated four input buffers; explicit bench load, no JFET."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_topology import measure as topology
from scripts.check_len_switches_input_normals import MASKS,RS,deck,target
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
FREQS=(20,300,1000,5000,10000,20000)
LOADS=(10000,100000);LIMITS=(.001,.05);IDLE=1e-8
def finite_deck(model,mask,driver,source,load):
    text=deck(mask,driver,source).strip().splitlines()
    rows=[".netlist","VP vp 0 12","VN vn 0 -12",*text[1:-1]]
    for i in range(4):
        rows.extend((f"XBUF{i} j{i} out{i} vp vn out{i} TL074",f"RL{i} out{i} 0 {load}"))
    return "\n".join(rows+[model.strip(),".end",""])
def verdict(v,t):
    if abs(t)<1e-15:
        err=float(abs(v));return {"active":False,"idle_v":err,"pass":err<=IDLE}
    if abs(v)<1e-15:return {"active":True,"pass":False,"reason":"near-zero actual"}
    e=v/t;db=float(abs(20*np.log10(abs(e))));deg=float(abs(np.angle(e,deg=True)))
    return {"active":True,"db":db,"deg":deg,"pass":db<=LIMITS[0] and deg<=LIMITS[1]}
def measure(directory,model_path):
    t=topology(directory)
    if [c["input_normal"] for c in t["channels"]]!=["GND","IN-1","IN-2","IN-3"]:raise ValueError("Original source normals differ.")
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));cases=list(itertools.product(MASKS,range(4),RS,LOADS))
    probes=tuple(f"{k}{i}" for k in ("j","out") for i in range(4))
    actual=ac_responses({str(i):finite_deck(model,m,d,s,l) for i,(m,d,s,l) in enumerate(cases)},FREQS,probes=probes)
    rows=[]
    for i,(m,d,s,l) in enumerate(cases):
        ideal=target(m,d,s)*2;v=np.asarray(actual[str(i)])
        statuses=[]
        for j,p in enumerate(probes):
            obs=[verdict(x,ideal[j]) for x in v[:,j]]
            statuses.append({"node":p,"active":obs[0]["active"],"passed":sum(a["pass"] for a in obs),"observed":len(obs),
                            "refused_hz":[f for f,a in zip(FREQS,obs) if not a["pass"]],
                            "max_db":max((a.get("db",0) for a in obs),default=None) if obs[0]["active"] else None,
                            "max_deg":max((a.get("deg",0) for a in obs),default=None) if obs[0]["active"] else None,
                            "max_idle_v":max((a["idle_v"] for a in obs),default=None) if not obs[0]["active"] else None,
                            "actual_complex_v":[[float(z.real),float(z.imag)] for z in v[:,j]]})
        rows.append({"jack_patched":m,"driven_input":d+1,"source_ohm":s,"explicit_load_ohm":l,"probes":statuses})
    return {"scope":"actual_translated_TL074_independent_input_buffers_only","model_sha256":TL074_SHA,"rail_v":12,
        "frequencies_hz":FREQS,"probe_nodes":probes,"limits_db_deg":LIMITS,"idle_limit_v":IDLE,"rows":rows,
        "actual_JFET_loading_qualified":False,"actual_shared_package_qualified":False,"original_vendor_model_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
