"""Exact FX passive mode/control-pot network with forced external VPOT and loads."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
from scripts import check_len_lfo_analog_threshold as worker
VREF=(1.,3.)
LOADS=(100000,1000000,10000000)
POSITIONS=((0.,.5,1.),(.25,.75,.5),(1.,0.,.25),(0.5,0.5,0.5))
PROBES=("ctl1","ctl2","ctl3","ctl4","i(vpot)")
LIMIT=1e-9

def deck(v,load,mode,pos,wrong=False):
    r=4700 if mode=="R1"and not wrong else 47000
    rows=["Original FX forced passive control boundary",f"Vpot vpot 0 {v:.17g}",f"Rmode vpot ctl1 {r}","R3 ctl1 0 47k",f"Rload1 ctl1 0 {load}"]
    for i,f in enumerate(pos,2):
        a=f*100000;b=(1-f)*100000
        rows += [f"Rbottom{i} ctl{i} 0 {a}" if a else f"Vbottom{i} ctl{i} 0 0",
                 f"Rtop{i} vpot ctl{i} {b}"if b else f"Vtop{i} vpot ctl{i} 0",
                 f"Rload{i} ctl{i} 0 {load}"]
    return [*rows,".op",".end"]

def reference(v,load,mode,pos):
    low=1/(1/47000+1/load);r=4700 if mode=="R1"else 47000
    first=v*low/(r+low);current=(v-first)/r;out=[first]
    for f in pos:
        a=f*100000;b=(1-f)*100000
        if a==0:x=0.;c=v/b
        elif b==0:x=v;c=v/a+v/load
        else:
            low=1/(1/a+1/load);x=v*low/(b+low);c=(v-x)/b
        out.append(x);current+=c
    return np.asarray([*out,-current])

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_len_fx_controls","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    t=topology(directory);rows=[]
    if len(t["ledger"])!=66:raise ValueError("Source not bound")
    for v,l,m,p in itertools.product(VREF,LOADS,("R1","R2"),POSITIONS):
        result=run(deck(v,l,m,p));obs=np.asarray(result["values"]);want=reference(v,l,m,p);e=float(max(abs(obs-want)))
        rows.append({"forced_vpot_V":v,"independent_CTl_load_ohm":l,"selected_source_resistor":m,"fixed_electrical_pot_fractions_CTL2_3_4":p,
                     "actual":obs.tolist(),"independent_KCL":want.tolist(),"max_absolute_error":e,"pass":e<=LIMIT,"warnings":result["warnings"]})
    neg=float(max(abs(np.asarray(run(deck(3.,100000,"R1",POSITIONS[0],True))["values"])-reference(3.,100000,"R1",POSITIONS[0]))))
    if neg<=LIMIT or not all(x["pass"]for x in rows):raise ValueError("Control network or wrong resistor failed")
    return {"scope":"conditional_original_FX_mode_switch_and_three_pot_passive_DC_only","probes":PROBES,
            "node_voltages_and_supply_current_units_V_V_V_V_A":True,"limit":LIMIT,"rows":rows,"cases":len(rows),"observations":len(rows)*len(PROBES),
            "passes":sum(x["pass"]for x in rows),"incorrect_R1_value_max_difference":neg,
            "actual_ABE_VPOT_voltage_qualified":False,"actual_ABE_control_input_loading_qualified":False,
            "actual_effect_mode_thresholds_qualified":False,"actual_pot_angle_and_switch_transition_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original directory")
