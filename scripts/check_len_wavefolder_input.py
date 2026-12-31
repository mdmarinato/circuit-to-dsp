"""Isolated original 499k / 100k input divider, explicit fixed bench boundary."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_topology import measure as topology
from scripts.spice_decks import ac_responses
FRACTIONS=(.1,.5,.9)
SOURCES=(0,1000,10000)
LOADS=(None,100000,1000000)
FREQS=(20,1000,20000)
LIMIT=2e-7
def audit(ledger):
    p={v["ref"]:v for v in ledger}
    for i,r in ((1,1),(2,16)):
        if p[f"R{r}"]["value"]!="499K" or p[f"R{r}"]["contacts"]!={"1":f"Net-(J{2*i-1}-PadT)","2":f"Net-(R{r}-Pad2)"}:
            raise ValueError("Exact input series resistor differs.")
        if p[f"RV{i}"]["value"]!="100K" or p[f"RV{i}"]["contacts"]!={"1":"GND","2":f"IN-ATTEN-{i}","3":f"Net-(R{r}-Pad2)"}:
            raise ValueError("Exact input pot contact differs.")
def deck(frac,source,load,*,series=499000):
    if frac not in FRACTIONS or source not in SOURCES or load not in LOADS:raise ValueError("Unknown explicit bench boundary.")
    rows=[".netlist",("Vinput jack 0 AC 1" if source==0 else "Vinput ext 0 AC 1")]
    if source:rows.append(f"RS ext jack {source}")
    rows += [f"Rseries jack top {series}",f"Rtop top wiper {100000*(1-frac):.17g}",f"Rbottom wiper 0 {100000*frac:.17g}"]
    if load is not None:rows.append(f"Rload wiper 0 {load}")
    return "\n".join(rows+[".end",""])
def expected(frac,source,load):
    bottom=100000*frac
    if load is not None:bottom=1/(1/bottom+1/load)
    upper=100000*(1-frac)
    total=source+499000+upper+bottom
    return np.array([(upper+bottom)/total,bottom/total])
def measure(directory):
    audit(topology(directory)["ledger"])
    cases=list(itertools.product((1,2),FRACTIONS,SOURCES,LOADS))
    decks={str(i):deck(frac,source,load) for i,(_,frac,source,load) in enumerate(cases)}
    decks["series_mutation"]=deck(.5,1000,100000,series=49900)
    decks["wiper_mutation"]=deck(.9,1000,100000)
    actual=ac_responses(decks,FREQS,probes=("top","wiper"))
    rows=[]
    for i,(channel,frac,source,load) in enumerate(cases):
        target=expected(frac,source,load);v=np.asarray(actual[str(i)])
        error=float(np.max(abs(v-target[None,:])))
        rows.append({"channel":channel,"fraction_from_ground":frac,"source_ohm":source,"explicit_bench_wiper_load_ohm":load,
                     "measured_wiper_gain":float(v[0,1].real),"expected_wiper_gain":float(target[1]),"max_complex_error_v":error,"pass":error<=LIMIT})
    controls=[]
    for label,frac in (("series_mutation",.5),("wiper_mutation",.1)):
        error=float(np.max(abs(np.asarray(actual[label])-expected(frac,1000,100000)[None,:])))
        controls.append({"control":label,"max_complex_error_v":error,"refused":error>LIMIT})
    return {"scope":"isolated_original_input_series_and_pot_resistance_divider_only","pot_total_ohm":100000,"series_ohm":499000,
            "fixed_resistance_fractions":FRACTIONS,"source_ohms":SOURCES,"explicit_bench_load_ohms":LOADS,"frequencies_hz":FREQS,
            "probe_nodes":["pot_top","pot_wiper"],"max_error_limit_v":LIMIT,"rows":rows,"negative_controls":controls,
            "opamp_input_load_qualified":False,"pot_taper_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
