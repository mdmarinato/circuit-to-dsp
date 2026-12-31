"""Actual two-channel ideal Filter2 fixed input normal holdout; no hardware claim."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_ideal_signal import deck,expected,PROBES,LIMIT
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.spice_decks import ac_responses
FREQS=(90,330,780,1800,4200,9300,18300)
MASKS=tuple(itertools.product((False,True),repeat=2))
PAIRS=((("hp",.2,.8,.25),("lp",.8,.2,.75)),(("bp",.8,.8,.75),("hp",.2,.2,.25)),(("lp",.2,.2,.75),("bp",.8,.8,.25)))
BOUNDARIES=((0,100000),(1000,10000))
CASES=tuple(itertools.product(MASKS,(0,1),range(len(PAIRS)),BOUNDARIES))
OUTPUTS=tuple(p+str(i) for i in (1,2) for p in PROBES)
def channel_rows(config,load,index):
    lines=deck(*config,0,load).strip().splitlines()[2:-1]
    result=[]
    for line in lines:
        v=line.split();n=4 if v[0].startswith("E") else 2
        if len(v)!=n+2:raise ValueError("Unexpected exact channel row.")
        result.append(" ".join([v[0]+str(index),*(x+str(index) if x!="0" else "0" for x in v[1:n+1]),v[-1]]))
    return result
def joint_deck(mask,d,pair,source,load):
    rows=[".netlist"]
    for i in (0,1):
        if mask[i]:
            rows.append(f"Vdrive{i} "+(f"external{i+1}" if source else f"jack{i+1}")+f" 0 AC {int(d==i)}")
            if source:rows.append(f"Rsource{i} external{i+1} jack{i+1} {source}")
    if not mask[1]:rows.append("Vnormal jack2 jack1 0")
    for i,config in enumerate(pair,1):rows.extend(channel_rows(config,load,i))
    return "\n".join(rows+[".end",""])
def predicted(mask,d,pair,source,load,hz):
    if mask[1]:
        return np.concatenate([expected(*config,source,load,hz) if mask[i] and d==i else np.zeros(len(PROBES),complex) for i,config in enumerate(pair)])
    if not mask[0] or d!=0:return np.zeros(len(OUTPUTS),complex)
    # Both identical input impedances connected in parallel upstream of the buffers.
    return np.concatenate([expected(*config,2*source,load,hz) for config in pair])
def measure(directory):
    r=switch_review(directory)
    if r["derived_fixed_mode_if_bridge_present"]!={"up":["HP"],"center":["BP"],"down":["LP"]}:raise ValueError("Original fixed bridge scope differs.")
    actual=ac_responses({str(i):joint_deck(mask,d,PAIRS[p],s,l) for i,(mask,d,p,(s,l)) in enumerate(CASES)},FREQS,probes=OUTPUTS)
    rows=[]
    for i,(mask,d,p,(s,l)) in enumerate(CASES):
        target=np.asarray([predicted(mask,d,PAIRS[p],s,l,h) for h in FREQS]);v=np.asarray(actual[str(i)])
        error=float(np.max(abs(v-target)))
        rows.append({"input_mask":mask,"driven_input":d+1,"pair_index":p,"source_ohm":s,"load_ohm":l,
                     "max_complex_error_v":error,"pass":error<=LIMIT,"output_peaks_v_per_unit":[float(np.max(abs(v[:,j]))) for j in (6,13)]})
    # Independent exact wrong-normal control: suppress source of input 2 instead of tie.
    config=PAIRS[0];wrong=joint_deck((True,True),0,config,1000,10000)
    x=np.asarray(ac_responses({"wrong":wrong},FREQS,probes=OUTPUTS)["wrong"])
    error=float(np.max(abs(x-np.asarray([predicted((True,False),0,config,1000,10000,h) for h in FREQS]))))
    return {"scope":"actual_fixed_ideal_Filter2_two_channel_normalled_input_signal_only","frequency_hz":FREQS,"probe_nodes":OUTPUTS,
        "pairs":PAIRS,"limit_v":LIMIT,"rows":rows,"wrong_normal_control":{"max_complex_error_v":error,"refused":error>LIMIT},
        "actual_switch_bridge_qualified":False,"actual_pot_taper_qualified":False,"actual_vendor_model_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),separators=(",",":"),allow_nan=False))
