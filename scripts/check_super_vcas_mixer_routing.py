"""Conditional DC four-lane mixer, exact visible root paths and artificial current inputs."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_visual_boundary import measure as visual, MIX
from scripts import check_len_lfo_analog_threshold as worker

STATES=tuple(itertools.product((False,True),repeat=3))
CURRENT_VECTORS=((50e-6,0.,0.,0.),(0.,-50e-6,0.,0.),
                 (20e-6,30e-6,-40e-6,50e-6),(50e-6,50e-6,50e-6,50e-6))
LOADS=(10000.,100000.)
A=1e8
LIMIT=2e-6
PROBES=tuple([f"tip{i}" for i in range(4)]+[f"tia{i}" for i in range(4)]+[f"root{i}" for i in range(3)])

def deck(states,currents,load,*,wrong=False):
    rows=["Conditional visible VCAs mixer DC, no actual VCA law"]
    for i,current in enumerate(currents):
        rows += [f"Iinject{i} 0 sum{i} {current:.17g}",
                 f"Eamp{i} tia{i} 0 0 sum{i} {A:.17g}",
                 f"Rf{i} tia{i} sum{i} 30k",f"Rjack{i} tia{i} tip{i} 1k"]
        if i==3 or not states[i]:
            rows += [f"Rload{i} tip{i} 0 {load:.17g}"]
        if i<3:
            if states[i]:
                rows += [f"Vnormal{i} tip{i} normal{i} 0"]
            rows += [f"Rin{i} normal{i} rootsum{i} 100k",
                     f"Rrootf{i} root{i} rootsum{i} 100k",
                     f"Eroot{i} root{i} 0 0 rootsum{i} {A:.17g}",
                     f"Rroute{i} root{i} sum{i+1} {'60k' if wrong and i==1 else '30k'}"]
    return [*rows,".op",".end"]

def reference(states,currents,load):
    tips=[];tias=[];roots=[]
    previous=0.
    for i,current in enumerate(currents):
        tia=-30000*current-previous
        connected=i<3 and states[i]
        effective=100000 if connected else load
        tip=tia*effective/(effective+1000)
        tips.append(tip);tias.append(tia)
        if i<3:
            previous=-tip if connected else 0.
            roots.append(previous)
    return tips+tias+roots

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_vcas_mixer_routing","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,datasheet):
    v=visual(directory,datasheet)
    if v["root_mixer_paths"]!=MIX or v["root_mixer_visible_input_feedback_output_ohm"]!=[100000,100000,30000] or v["template_physical_suffix_mapping"]is not None:
        raise ValueError("Root visual path changed")
    rows=[]
    for states,currents,load in itertools.product(STATES,CURRENT_VECTORS,LOADS):
        wanted=reference(states,currents,load);observed=run(deck(states,currents,load))
        error=float(max(abs(np.asarray(observed["values"])-wanted)))
        rows.append({"symbol_assumed_normal_closed":states,"forced_injected_current_A":currents,
                     "plugged_output_load_ohm":load,"actual":observed["values"],"ideal_independent":wanted,
                     "max_error_V":error,"pass":error<=LIMIT})
    conditions=((True,True,True),CURRENT_VECTORS[-1],10000.)
    wrong=run(deck(*conditions,wrong=True))
    neg=float(max(abs(np.asarray(wrong["values"])-reference(*conditions))))
    if neg<=LIMIT:raise ValueError("Wrong middle root mix resistor escaped")
    # Author describes OUT4 as a four-channel mix and OUT2 + OUT4 as
    # independent pairs. Use isolated first-pair injections to challenge
    # both behaviours, separately from the numerical reference error.
    author_cases=[]
    for load in LOADS:
        for currents in CURRENT_VECTORS[:2]:
            full=next(r for r in rows if r["symbol_assumed_normal_closed"]==(True,True,True)
                      and r["forced_injected_current_A"]==currents and r["plugged_output_load_ohm"]==load)
            split=next(r for r in rows if r["symbol_assumed_normal_closed"]==(True,False,True)
                       and r["forced_injected_current_A"]==currents and r["plugged_output_load_ohm"]==load)
            author_cases.append({"load_ohm":load,"injection_A":currents,
                "OUT4_full_mix_V":full["actual"][3],"OUT2_split_V":split["actual"][1],
                "OUT4_split_V":split["actual"][3],
                "pass":abs(full["actual"][3])>.1 and abs(split["actual"][1])>.1 and abs(split["actual"][3])<=LIMIT})
    leak=run(deck((True,True,True),CURRENT_VECTORS[0],10000.))["values"][3]
    if abs(leak)<=LIMIT:raise ValueError("Incorrect OUT2 carry leaked undetected")
    return {"scope":"visible_four_VCA_TIA_and_root_mixer_conditional_DC_not_physical_switching",
            "lane_order":["top.L","top.R","bottom.L","bottom.R"],
            "conditioned_normal_states":8,"cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "probes":PROBES,"limit_V":LIMIT,"linear_amplifier_hypothetical_gain":A,
            "rows":rows,"wrong_middle_30k_error_V":neg,
            "author_product_behavior_url":"https://www.supersynthesis.com/products/vcas",
            "author_routing_checks":author_cases,
            "author_routing_passes":sum(c["pass"] for c in author_cases),
            "wrong_OUT2_carry_OUT4_V":leak,
            "native_jack_contact_or_hierarchy_suffix_mapping_qualified":False,
            "actual_TL074_and_V2164_laws_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--datasheet",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.datasheet:print(json.dumps(measure(a.directory,a.datasheet),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and manufacturer pin table")
