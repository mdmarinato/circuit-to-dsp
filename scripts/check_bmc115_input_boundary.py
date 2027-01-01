"""Two source coupling feeds and common bias return, without transistor fit."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
FREQS=(1,5,20,100,1000,5000,20000,40000)
DRIVES=((1.,0.),(0.,1.),(1.,1.),(1.,-1.))
LOADS=(None,100000.)
PROBES=("bl","br","bias")
LIMIT=1e-9
def reference(feed,drive,load,hz,omit=False):
    s=2j*np.pi*hz
    g=np.array([1/(feed+1/(s*1e-5)),1/(39000+1/(s*1e-5))])
    gc=1/470;top=1/10000+(0 if load is None else 1/load)
    m=np.array([[g[0]+gc+top,0,-gc],[0,g[1]+gc+top,-gc],[-gc,-gc,2*gc+(0 if omit else 1/2200)+s*1e-5]],complex)
    return np.linalg.solve(m,np.array([g[0]*drive[0],g[1]*drive[1],0]))
def deck(feed,drive,load,omit=False):
    lines=[".netlist","Vrail rail 0 DC 12 AC 0"]
    for side,v,r in zip(("l","r"),drive,(feed,39000)):
        lines += [f"V{side} v{side} 0 AC {abs(v)} {180 if v<0 else 0}",f"Rfeed{side} v{side} c{side} {r}",
                  f"C{side} b{side} c{side} 10u",f"Rup{side} rail b{side} 10k",f"Rdown{side} b{side} bias 470"]
        if load is not None:lines.append(f"Rload{side} b{side} 0 {load}")
    if not omit:lines.append("Rbias bias 0 2.2k")
    return "\n".join(lines+["Cbias bias 0 10u",".end",""])
def measure():
    configs=list(itertools.product((120000.,100000.),DRIVES,LOADS))
    data=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(feed,d,l)in enumerate(configs):
        for hz,a in zip(FREQS,data[str(i)]):
            w=reference(feed,d,l,hz);err=float(max(abs(np.asarray(a)-w)))
            rows.append({"feed_ohm":feed,"imposed_drive":d,"imposed_base_load_ohm":l,"hz":hz,
                  "actual":[[z.real,z.imag]for z in a],"expected":[[z.real,z.imag]for z in w],"max_error":err,"numeric_pass":err<=LIMIT})
    c=(120000.,(1.,0.),100000.)
    mutant=ac_responses({"omit":deck(*c,omit=True)},(1,),probes=PROBES)["omit"][0]
    e=float(max(abs(np.asarray(mutant)-reference(*c,1))))
    alt=max(float(max(abs(reference(120000.,d,l,hz)-reference(100000.,d,l,hz))))for d,l,hz in itertools.product(DRIVES,LOADS,FREQS))
    return {"scope":"BMC115_two_AC_couplings_shared_bias_literal_and_prose_feed_alternatives",
         "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,
         "missing_2p2k_return_mutant_error":e,"max_120k_vs_100k_source_difference_v_per_v":alt,
         "actual_BJT_input_impedance_and_DC_bias_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
