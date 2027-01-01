"""Shared step bank with conditional wiper loads; no assumed physical mux leakage."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
POSITIONS=((0.,.1,.25,.5,.75,.9,1.,.4),(.5,)*8,(1.,)*8)
ADDR=((0,1,2,3),(3,3,3,3),(6,6,0,7),(1,3,5,7))
LOADS=(None,1000000.,100000.)
def reference(mode,f,addr,l):
    gs=[];ratios=[]
    for i,x in enumerate(f):
        top=100000*(1-x);bottom=100000*x
        n=addr.count(i)
        b=0. if bottom==0 else 1/(1/bottom+(0 if l is None else n/l))
        gs.append(1/(top+b));ratios.append(b/(top+b))
    bank=5 if mode=="full"else 5/(1+10000*sum(gs))
    return [bank,*[bank*r for r in ratios]]
def deck(mode,f,addr,l):
    lines=["BMC112 source step bank loaded wipers","Vfive five 0 5","Vzero zero 0 0"]
    bank="five"if mode=="full"else "bank"
    if mode=="fine":lines.append("Rfine five bank 10k")
    nodes=[]
    for i,x in enumerate(f):
        w="zero"if x==0 else bank if x==1 else f"w{i}"
        if x>0:lines.append(f"Rlow{i} {w} zero {100000*x}")
        if x<1:lines.append(f"Rhigh{i} {bank} {w} {100000*(1-x)}")
        nodes.append(w)
    if l is not None:
        for j,i in enumerate(addr):
            if nodes[i]!="zero":lines.append(f"Rload{j} {nodes[i]} zero {l}")
    return lines+[".op",".end"],(bank,*nodes)
def measure():
    rows=[]
    for mode,f,addr,l in itertools.product(("full","fine"),POSITIONS,ADDR,LOADS):
        w=reference(mode,f,addr,l);d,p=deck(mode,f,addr,l);g=spice(d,p);err=max(abs(x-y)for x,y in zip(w,g))
        rows.append({"range_mode":mode,"electrical_positions":f,"settled_addresses":addr,"imposed_wiper_load_ohm_each":l,
            "actual_v":g,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT})
    unloaded=[q["actual_v"][0]for q in rows if q["range_mode"]=="fine"and q["imposed_wiper_load_ohm_each"]is None]
    return {"scope":"BMC112_shared_track_bank_forced_5V_and_imposed_direct_wiper_loads",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"unloaded_fine_range_v":unloaded[0],
        "author_fine_range_p2_v":2.6,"author_fine_range_p3_v":2.7,
        "actual_regulator_mux_and_buffer_input_impedance_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
