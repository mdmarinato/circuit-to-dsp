"""Open-loop source resonance routing with the drawn feedback capacitor."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_super_vcas_slider_cv import segment
FREQS=(1,20,100,1000,5000,10000,20000,40000)
DRIVES=((1.,0.),(0.,1.),(1.,1.),(1.,-1.))
FRACTIONS=((0.,0.),(.5,.5),(1.,1.),(.25,.75))
LOADS=(470.,10000.)
A=1e8
LIMIT=1e-6
PROBES=("iw","xw","first","second","ret")
def source(v,f,floor,loaded):
    bot=100000*f+floor
    low=1/(1/bot+(1/100000 if loaded else 0))
    return v*low/(low+100000*(1-f))
def reference(route,drive,f,load,hz):
    iw=source(drive[0],f[0],220,True)
    xw=source(drive[1],f[1],1000,route!="open")
    first=-iw-(xw if route=="SC"else 0)
    fb=220000/(1+2j*np.pi*hz*220000*1e-10)
    second=-fb*(first+(xw if route=="SA"else 0))/100000
    ret=second*load/(39000+load+1/(2j*np.pi*hz*10e-6))
    return np.array([iw,xw,first,second,ret])
def deck(route,drive,f,load,mutant=False):
    lines=[".netlist"]
    for tag,value,t,floor,w in zip(("i","x"),drive,f,(220,1000),("iw","xw")):
        lines.extend([f"V{tag} {tag}src 0 AC {abs(value)} {180 if value<0 else 0}",
                      segment(tag+"upper",tag+"src",w,100000*(1-t)),segment(tag+"lower",w,tag+"floor",100000*t),
                      f"R{tag}floor {tag}floor 0 {floor}"])
    lines += ["Rinternal iw nm1 100k","Rfb1 first nm1 100k",f"Efirst first 0 0 nm1 {A}",
              "Rcouple first nm2 100k","Rfb2 second nm2 220k",f"Esecond second 0 0 nm2 {A}",
              "Rret second co 39k","Creturn co ret 10u",f"Rforcedbase ret 0 {load}"]
    if not mutant:lines.append("Cfb second nm2 100p")
    if route!="open":lines.append(f"Rext xw {'nm2' if route=='SA' else 'nm1'} 100k")
    return "\n".join(lines+[".end",""])
def measure():
    configs=list(itertools.product(("SA","SC","open"),DRIVES,FRACTIONS,LOADS))
    data=ac_responses({str(i):deck(*c)for i,c in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for i,(route,d,f,l)in enumerate(configs):
        for hz,a in zip(FREQS,data[str(i)]):
            w=reference(route,d,f,l,hz);err=float(max(abs(np.asarray(a)-w)))
            rows.append({"switch_route":route,"imposed_drives":d,"electrical_fractions":f,"forced_base_load_ohm":l,
                         "hz":hz,"actual":[[v.real,v.imag]for v in a],"expected":[[v.real,v.imag]for v in w],"max_error":err,"numeric_pass":err<=LIMIT})
    c=("SC",(0.,1.),(1.,1.),10000.)
    alt=ac_responses({"no100p":deck(*c,mutant=True)},(40000,),probes=PROBES)["no100p"][0]
    e=float(max(abs(np.asarray(alt)-reference(*c,40000))))
    return {"scope":"BMC115_open_loop_source_resonance_routes_with_drawn_100pF_linear_feedback",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,"omitted_100pF_mutant_error":e,
        "open_route_is_disconnected_test_not_claimed_toggle_detent":True,"actual_leds_opamp_bandwidth_and_closed_loop_stability_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
