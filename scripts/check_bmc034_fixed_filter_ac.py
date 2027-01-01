"""One visible BMC034 filter with imposed joint switch states and finite ideal amplifiers."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
from scripts.check_bmc054_level_dc import A
CAPS=(20e-9,22e-9)
STATES=("open",0.,100.,400.)
FRACTIONS=(0.,.5,1.)
LOADS=((10000.,22000.,47000.),(100000.,100000.,100000.))
FREQS=(5,10,20,100,1000,5000,10000,20000,40000)
LIMIT=1e-7
PROBES=("hp","bp","lp","hpo","bpo","lpo")
def resonance(f):
    return 2200+100000*f,20000+100000*(1-f)
def reference(cap,state,f,loads,hz):
    rg,rb=resonance(f);gs=1/10000+1/rb+1/rg
    a=(1/10000)/gs;b=(1/rb)/gs
    g=1/470000+(0 if state=="open"else 1/(1000+state))
    s=2j*math.pi*hz
    k=-g/(g/A+s*cap*(1+1/A))
    hgain=A/(1+A/2)
    hp=hgain*a/(1-hgain*b*k+hgain*k*k/2)
    bp=k*hp;lp=k*bp
    return [hp,bp,lp,*[v*l/(l+1000)for v,l in zip((hp,bp,lp),loads)]]
def deck(cap,state,f,loads):
    rg,rb=resonance(f)
    lines=[".netlist","Rinputreturn in 0 100k","Rinput in hpplus 10k",
           f"Rrg hpplus 0 {rg}",f"Rrb bp hpplus {rb}","Rhpf hp hpminus 10k","Rlp lp hpminus 10k",
           "Ghp 0 ihp hpplus hpminus 1",f"Rhpamp ihp 0 {A}","Ehp hp 0 ihp 0 1"]
    for tag,prev,out in (("b","hp","bp"),("l","bp","lp")):
        minus=out+"minus";internal="i"+out
        lines += [f"Rperm{tag} {prev} {minus} 470k",f"Cint{tag} {minus} {out} {cap:.17g}",
                   f"Gamp{tag} 0 {internal} 0 {minus} 1",f"Ramp{tag} {internal} 0 {A}",f"Ebuf{tag} {out} 0 {internal} 0 1"]
        if state!="open":lines.append(f"Rclosed{tag} {prev} {minus} {1000+state}")
    for tag,l in zip(("hp","bp","lp"),loads):lines.extend([f"Rs{tag} {tag} {tag}o 1k",f"Rl{tag} {tag}o 0 {l}"])
    return "\n".join(lines+[".end",""])
def measure():
    cases=list(itertools.product(CAPS,STATES,FRACTIONS,LOADS));got=ac_responses({str(i):deck(*c)for i,c in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(cap,state,f,loads)in enumerate(cases):
        for hz,g in zip(FREQS,got[str(i)]):
            w=reference(cap,state,f,loads,hz);err=max(abs(a-b)for a,b in zip(w,g))
            rows.append({"integrator_cap_f":cap,"imposed_joint_switch_state_ohm":state,"resonance_fraction_from_grounded_end":f,
                         "output_loads_ohm":loads,"frequency_hz":hz,"expected":[[q.real,q.imag]for q in w],
                         "actual":[[q.real,q.imag]for q in g],"max_error_v_per_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC034_single_visible_filter_fixed_joint_switch_state_finite_ideal_AC",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_per_v":LIMIT,"actual_switch_resistance_and_timing_qualified":False,
            "actual_second_channel_connectivity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
