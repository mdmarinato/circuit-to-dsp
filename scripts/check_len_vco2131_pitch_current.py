"""Actual translated TL074 pitch-control currents into a forced virtual ground.

No proprietary oscillator law, HF TRACK output or physical calibration fit.
Fixed pot resistance fractions, ideal reference and sourced jack boundaries.
"""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as dc_worker

STATES=("ground","open_midpoint","reference")
# pitch source voltage, FM source voltage, coarse/fine/mod/trim fixed resistive fractions
CASES=((0.,0.,.1,.5,.1,.2),(2.5,1.2,.6,.35,.5,.45),(-2.,-1.5,.85,.7,.9,.8),(5.,3.,.3,.9,.25,.65))
SOURCES=(0.,1000.)
PROBES=("pitchout","octout","coarseout","fineout","modout","trim","vsense#branch")
VREF=2.5
V_LIMIT=.005
I_LIMIT=.2e-6


def audit(t):
    q={v["ref"]:v for v in t["ledger"]}
    for ref,val,pins in (
        ("RV1","100K",{1:"GND",2:"CV-FREQ-FINE",3:"VREF+"}),
        ("RV2","100K",{1:"GND",2:"CV-FREQ-COARSE",3:"VREF+"}),
        ("RV3","100K",{1:"GND",2:"CV-FREQ-MOD",3:"CV-FREQ-MOD-IN"}),
        ("R2","4M7",{1:"CV-FREQ-1VOCT",2:"GND"}),
        ("R5","100K",{1:"VREF+",2:"CV-FREQ-OCTAVE"}),
        ("R6","100K",{1:"GND",2:"CV-FREQ-OCTAVE"}),
        ("R15","125K",{1:"EXPO-FREQ-2131",2:"Net-(U5B--)"}),
        ("R16","125K",{1:"EXPO-FREQ-2131",2:"Net-(U5B--)"}),
        ("R17","100K",{1:"EXPO-FREQ-2131",2:"Net-(U5C--)"}),
        ("R18","62K",{1:"EXPO-FREQ-2131",2:"Net-(U6A--)"}),
        ("R19","1M5",{1:"EXPO-FREQ-2131",2:"Net-(U6B--)"}),
        ("R20","1M5",{1:"EXPO-FREQ-2131",2:"Net-(U6B--)"}),
        ("R21","100K",{1:"EXPO-FREQ-2131",2:"Net-(U6D--)"}),
        ("R22","100K",{1:"EXPO-FREQ-2131",2:"VREF+"}),
        ("R23","100K",{1:"EXPO-FREQ-2131",2:"Net-(R23-Pad2)"})):
        if q[ref]["value"]!=val or q[ref]["contacts"]!={str(k):v for k,v in pins.items()}:
            raise ValueError("Original pitch control connection differs: "+ref)
    for ref,pins in (("U5",{5:"CV-FREQ-OCTAVE",6:"Net-(U5B--)",7:"Net-(U5B--)",8:"Net-(U5C--)",9:"Net-(U5C--)",10:"CV-FREQ-1VOCT"}),
                     ("U6",{1:"Net-(U6A--)",2:"Net-(U6A--)",3:"CV-FREQ-COARSE",5:"CV-FREQ-FINE",6:"Net-(U6B--)",7:"Net-(U6B--)",12:"CV-FREQ-MOD",13:"Net-(U6D--)",14:"Net-(U6D--)"})):
        if q[ref]["manufacturer_part"]!="TL074BCN" or any(q[ref]["contacts"].get(str(k))!=v for k,v in pins.items()):
            raise ValueError("Original pitch follower topology differs: "+ref)


def line(k,a,b,r):
    return f"R{k} {a} {b} {r:.17g}" if r else f"V{k} {a} {b} 0"


def deck(model,state,values,rs,wrong=False):
    pitch,fm,coarse,fine,mod,trim=values
    rows=["Forced pitch current boundary","Vref ref 0 2.5","Vplus vp 0 12","Vminus vn 0 -12","Vsense expo 0 0",
          f"Vpitch pitchsrc 0 {pitch}",line("pitchsrc","pitchsrc","pitch",rs),"Rpitchleak pitch 0 4.7Meg",
          f"Vmod modsrc 0 {fm}",line("modsrc","modsrc","modtip",rs),"Roct1 ref octave 100k","Roct2 octave 0 100k"]
    if state!="open_midpoint":rows.append(line("octsw","octave","0" if state=="ground" else "ref",0))
    for k,q,top,r in (("coarse",coarse,"ref",100000),("fine",fine,"ref",100000),("mod",mod,"modtip",100000),("trim",trim,"ref",5000)):
        rows.extend((line(k+"a","0",k,r*q),line(k+"b",k,top,r*(1-q))))
    for node,ch in (("pitch","pitchout"),("octave","octout"),("coarse","coarseout"),("fine","fineout"),("mod","modout")):
        rows.append(f"X{ch} {node} {ch} vp vn {ch} TL074")
    rows.extend(("R15 octout expo 125k","R16 octout expo 125k",
                 f"R17 pitchout expo {125000 if wrong else 100000}","R18 coarseout expo 62k","R19 fineout expo 1.5Meg",
                 "R20 fineout expo 1.5Meg","R21 modout expo 100k","R22 ref expo 100k","R23 trim expo 100k"))
    return rows+model.strip().splitlines()+[".op",".end"]


def reference(state,values,rs):
    pitch,fm,coarse,fine,mod,trim=values
    pitch*=4700000/(4700000+rs)
    fm*=100000/(100000+rs)
    octave={"ground":0.,"open_midpoint":1.25,"reference":2.5}[state]
    trimv=VREF*trim*100000/(100000+5000*trim*(1-trim))
    out=[pitch,octave,VREF*coarse,VREF*fine,fm*mod,trimv]
    total=sum(v/r for v,r in zip(out,(100000,62500,62000,750000,100000,100000)))+VREF/100000
    return out+[total]


def run(lines):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vco2131_pitch_current","--worker"],input=json.dumps(lines),
                     text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(q.stdout)["values"]


def measure(directory,model_path):
    audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    for state,case,rs in itertools.product(STATES,CASES,SOURCES):
        actual=run(deck(model,state,case,rs));want=reference(state,case,rs)
        err=abs(np.asarray(actual)-want)
        rows.append({"octave_switch":state,"control_values_and_resistance_fractions":case,"source_ohm":rs,
                     "actual":actual,"ideal":want,"max_voltage_error_V":float(max(err[:-1])),
                     "current_error_A":float(err[-1]),"pass":bool(max(err[:-1])<=V_LIMIT and err[-1]<=I_LIMIT)})
    args=("open_midpoint",CASES[-1],1000.)
    wrong=abs(run(deck(model,*args,wrong=True))[-1]-reference(*args)[-1])
    if wrong<=I_LIMIT:raise ValueError("Wrong pitch injection resistor escaped check.")
    return {"scope":"actual_translated_TL074_VCO_pitch_network_forced_ground_current_only",
            "model_sha256":TL074_SHA,"forced_reference_V":2.5,"forced_expo_input_V":0.,
            "HF_TRACK_branch_unmodeled":True,"probes":PROBES,"voltage_limit_V":V_LIMIT,"current_limit_A":I_LIMIT,
            "rows":rows,"observations":sum(len(r["actual"]) for r in rows),"cases_passed":sum(r["pass"] for r in rows),
            "wrong_pitch_injection_resistor_current_error_A":wrong,"actual_SSI2131_exponential_current_qualified":False,
            "installed_pot_wiper_taper_qualified":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original pinned sources and exact macro.")
