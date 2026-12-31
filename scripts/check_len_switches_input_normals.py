"""Independent four-jack passive normalled-input loading, buffers omitted."""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_topology import measure as topology
from scripts.spice_decks import ac_responses
MASKS=tuple(itertools.product((False,True),repeat=4))
FREQS=(20,1000,20000)
RS=(1000,10000);LIMIT=1e-10
def deck(mask,driver,rs):
    rows=[".netlist"]
    for i,patched in enumerate(mask):
        if patched:
            rows += [f"Vdrive{i} ext{i} 0 AC {int(i==driver)}",f"Rs{i} ext{i} j{i} {rs}"]
        else:rows.append(f"Vnormal{i} j{i} "+(f"j{i-1}" if i else "0")+" 0")
        rows.append(f"Rin{i} j{i} 0 100k")
    return "\n".join(rows+[".end",""])
def target(mask,driver,rs):
    # Unpatched consecutive jacks belong to nearest patched predecessor.
    parent=-1;parents=[]
    for i,s in enumerate(mask):
        if s:parent=i
        parents.append(parent)
    n=parents.count(driver)
    gain=0 if not n else (100000/n)/(rs+100000/n)
    return [gain if p==driver else 0 for p in parents]
def measure(directory):
    r=topology(directory)
    if [v["input_normal"] for v in r["channels"]]!=["GND","IN-1","IN-2","IN-3"]:raise ValueError("Original input normal differs.")
    cases=list(itertools.product(MASKS,range(4),RS))
    decks={str(i):deck(m,d,s) for i,(m,d,s) in enumerate(cases)}
    decks["wrong_normal"]=deck((True,False,False,False),0,1000).replace("Vnormal2 j2 j1 0","Vnormal2 j2 0 0")
    actual=ac_responses(decks,FREQS,probes=("j0","j1","j2","j3"));rows=[]
    for i,(m,d,s) in enumerate(cases):
        error=float(np.max(abs(np.asarray(actual[str(i)])-np.asarray(target(m,d,s)))))
        rows.append({"jack_patched":m,"driver":d+1,"source_ohm":s,"max_complex_error_v":error,"pass":error<=LIMIT})
    e=float(np.max(abs(np.asarray(actual["wrong_normal"])-np.asarray(target((True,False,False,False),0,1000)))))
    return {"scope":"actual_passive_four_input_normal_loading_fixed_resistance_no_opamp_load",
        "frequencies_hz":FREQS,"limit_v":LIMIT,"rows":rows,"negative_control":{"max_complex_error_v":e,"refused":e>LIMIT},
        "actual_jack_switch_qualified":False,"actual_buffer_load_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),separators=(",",":"),allow_nan=False))
