"""Isolated source active and passive pitch filtering; clamp branches not conducting."""
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
FREQS=(20,100,500,1000,1591.55,3000,10000,15915.5,20000,40000,100000,1000000)
LIMIT=1e-8
CASES={"source_unloaded":(True,True,None),"source_100k":(True,True,100000.),
       "source_1M":(True,True,1000000.),"mutation_without_active_C":(False,True,None),
       "mutation_without_passive_C":(True,False,None)}
def ref(hz,active,passive,load):
    s=2j*math.pi*hz
    a=-1/(1+s*100000*1e-9*active)
    b=a/(1+1000*((0 if load is None else 1/load)+s*1e-8*passive))
    return a,b
def deck(active,passive,load):
    d=[".netlist","Rinput in minus 100k","Rfeedback raw minus 100k","Oamp raw minus 0","Rseries raw adc 1k"]
    if active:d.append("Cactive raw minus 1n")
    if passive:d.append("Cpassive adc 0 10n")
    if load is not None:d.append(f"Rload adc 0 {load}")
    return "\n".join(d+[".end",""])
def measure():
    got=ac_responses({k:deck(*v)for k,v in CASES.items()},FREQS,probes=("raw","adc"))
    rows=[]
    for k,v in CASES.items():
        for hz,p in zip(FREQS,got[k]):
            w=ref(hz,*v);err=max(abs(a-b)for a,b in zip(p,w))
            rows.append({"case":k,"hz":hz,"actual":[[z.real,z.imag]for z in p],"error":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC117_source_two_pitch_filter_stages_with_imposed_small_signal_source_and_inactive_clamps",
            "rows":rows,"passes":sum(x["numeric_pass"]for x in rows),"limit":LIMIT,
            "active_ideal_pole_hz":1/(2*math.pi*100000*1e-9),"passive_ideal_unloaded_pole_hz":1/(2*math.pi*1000*1e-8),
            "mutation_without_active_max_error_v_per_v":max(abs(x[1]-y[1])for x,y in zip(got["source_unloaded"],got["mutation_without_active_C"])),
            "mutation_without_passive_max_error_v_per_v":max(abs(x[1]-y[1])for x,y in zip(got["source_unloaded"],got["mutation_without_passive_C"])),
            "actual_TL074_diode_capacitance_ADC_sampling_and_firmware_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
