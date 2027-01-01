"""Source-specific differential readout and independent send/output terminal loads."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_super_vcas_slider_cv import segment
DRIVES=((1.,0.),(0.,1.),(1.,-1.),(1.,1.))
SOURCES=((0.,0.),(100.,1000.),(1000.,100.))
LOADS=((1000.,100000.),(100000.,1000.),(10000.,10000.))
FRACTIONS=(0.,.5,1.)
FREQS=(1,5,20,100,1000,10000,20000,40000)
PROBES=("inp","raw","out","rs","ires")
A=1e8
LIMIT=1e-7
def deck(drive,sources,loads,f,mutant=False):
    lines=[".netlist"]
    for s,v,r in zip(("m","p"),drive,sources):
        lines.append(f"V{s} v{s} 0 AC {abs(v)} {180 if v<0 else 0}")
        node="v"+s
        if r:lines.append(f"Rsrc{s} {node} s{s} {r}");node="s"+s
        lines.extend([f"C{s} {node} c{s} 10u",f"Rin{s} c{s} in{s} 10k"])
    rf="470k"if mutant else"1meg"
    return "\n".join(lines+[f"Rfb raw inm {rf}",f"Rpositive inp 0 {rf}",f"Eamp raw 0 inp inm {A}",
        "Rout raw out 1k","Rsend raw rs 1k",f"Rloadout out 0 {loads[0]}",f"Rloadsend rs 0 {loads[1]}",
        segment("top","raw","ires",100000*(1-f)),segment("bottom","ires","floor",100000*f),
        "Rfloor floor 0 220","Rforcedinput ires 0 100k",".end",""])
def reference(drive,sources,loads,f,hz):
    zm,zp=[10000+r+1/(2j*np.pi*hz*10e-6)for r in sources]
    rf=1000000.
    p=drive[1]*rf/(zp+rf)
    raw=A*(p-drive[0]*rf/(zm+rf))/(1+A*zm/(rf+zm))
    bottom=220+100000*f;low=1/(1/bottom+1/100000)
    ires=raw*low/(low+100000*(1-f))
    return np.array([p,raw,raw*loads[0]/(1000+loads[0]),raw*loads[1]/(1000+loads[1]),ires])
def measure():
    configs=list(itertools.product(DRIVES,SOURCES,LOADS,FRACTIONS))
    data=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(d,s,l,f)in enumerate(configs):
        for hz,a in zip(FREQS,data[str(i)]):
            w=reference(d,s,l,f,hz);err=float(max(abs(np.asarray(a)-w)))
            rows.append({"drive":d,"forced_source_ohm":s,"imposed_loads_ohm":l,"internal_electrical_fraction":f,
                "hz":hz,"actual":[[v.real,v.imag]for v in a],"expected":[[v.real,v.imag]for v in w],"max_error":err,"numeric_pass":err<=LIMIT})
    c=(DRIVES[2],SOURCES[0],LOADS[2],.5)
    alt=ac_responses({"alt":deck(*c,mutant=True)},(1000,),probes=PROBES)["alt"][0]
    mutant=float(max(abs(np.asarray(alt)-reference(*c,1000))))
    return {"scope":"BMC115_AC_coupled_differential_readout_100_gain_independent_output_and_send_loads",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,
        "parent_gain_mutant_error":mutant,"actual_opamp_bandwidth_output_impedance_and_loop_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
