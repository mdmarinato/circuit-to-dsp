"""Two explicit one-pole candidate bandwidth assumptions, not vendor macromodel."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_bmc115_readout import deck as ideal_deck,PROBES,reference as ideal_ref
A0=200000.
GBW=(3e6,5.25e6)
FREQS=(20,100,1000,5000,10000,20000,40000,100000)
DRIVES=((1.,-1.),(1.,1.),(1.,0.))
SOURCES=((0.,0.),(100.,1000.))
LOADS=((10000.,10000.),(100000.,1000.))
LIMIT=1e-6
def reference(d,s,l,gbw,hz):
    a=A0/(1+1j*hz*A0/gbw)
    zm,zp=[10000+r+1/(2j*np.pi*hz*10e-6)for r in s]
    rf=1e6;p=d[1]*rf/(zp+rf)
    raw=a*(p-d[0]*rf/(zm+rf))/(1+a*zm/(rf+zm))
    low=1/(1/50220+1/100000)
    return np.array([p,raw,raw*l[0]/(1000+l[0]),raw*l[1]/(1000+l[1]),raw*low/(low+50000)])
def deck(d,s,l,gbw):
    lines=[]
    for line in ideal_deck(d,s,l,.5).splitlines():
        if line.startswith("Eamp "):
            lines.extend(["Gamp 0 pole inp inm 1",f"Rpole pole 0 {A0}",f"Cpole pole 0 {1/(2*np.pi*gbw):.17g}","Eamp raw 0 pole 0 1"])
        else:lines.append(line)
    return "\n".join(lines)+"\n"
def measure():
    configs=list(itertools.product(DRIVES,SOURCES,LOADS,GBW))
    data=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(d,s,l,g)in enumerate(configs):
        for hz,a in zip(FREQS,data[str(i)]):
            w=reference(d,s,l,g,hz);err=float(max(abs(np.asarray(a)-w)));old=ideal_ref(d,s,l,.5,hz)
            rows.append({"drive":d,"imposed_source_ohm":s,"imposed_loads_ohm":l,"assumed_GBW_Hz":g,"hz":hz,
                "actual":[[v.real,v.imag]for v in a],"expected":[[v.real,v.imag]for v in w],"max_error":err,"numeric_pass":err<=LIMIT,
                "ideal_readout_raw_difference":float(abs(w[1]-old[1]))})
    d=(1.,-1.);s=(0.,0.);l=(10000.,10000.);hz=20000
    contrast=abs(reference(d,s,l,GBW[0],hz)[1]-reference(d,s,l,GBW[1],hz)[1])
    return {"scope":"BMC115_readout_two_conditional_single_pole_GBW_assumptions","rows":rows,
      "passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,"assumed_DC_open_loop_gain":A0,
      "20kHz_candidate_raw_gain_difference_v_per_v":float(contrast),
      "installed_TL084_vendor_model_and_closed_loop_stability_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
