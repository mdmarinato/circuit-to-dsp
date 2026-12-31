"""Original Quad VCA level/CV passive loading and selected ideal jack normals.

The +5 V reference and TL074 input bias ports are forced ideal. Fixed pot
resistance fractions and explicit diagnostic source impedance; no actual
SSI2164 gain, installed taper, switch or LM4040 behavior.
"""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_topology import measure as topology
from scripts import check_len_lfo_analog_threshold as dc_worker
MASKS=list(itertools.product((False,True),repeat=4)) # True: externally patched
SETTINGS=(((0,.25,.75,1.),(1.,.75,.25,0.)),((.15,.35,.65,.85),(.85,.65,.35,.15)))
STIM=(.8,2.5,-1.2,4.5)
SOURCES=(0.,1000.)
VBIAS=5*11000/(25500+11000)
PROBES=tuple(f"{b}{i}" for b in ("tip","level","cv") for i in range(1,5))
LIMIT=1e-10

def rline(k,a,b,r):return f"R{k} {a} {b} {r:.17g}" if r else f"V{k} {a} {b} 0"

def deck(mask,level,cv,source,wrong=False):
    lines=["Forced original VCA CV panel","Vref ref 0 5",f"Vbias bias 0 {VBIAS:.17g}"]
    for j in range(4):
        i=j+1
        if mask[j]:
            lines += [f"Vsource{i} src{i} 0 {STIM[j]:.17g}",rline(f"src{i}",f"src{i}",f"tip{i}",source)]
        else:lines += [rline(f"normal{i}",f"tip{i}",f"tip{i-1}" if j else "0",0.)]
        for base,q,a,load in (("level",level[j],"ref",75000),("cv",cv[j],f"tip{i}",150000)):
            if wrong and i==2 and base=="cv":load=15000
            n=f"{base}{i}"
            lines.extend((rline(n+"a","0",n,q*100000),rline(n+"b",n,a,(1-q)*100000),f"Rload{n} {n} bias {load}"))
    return lines+[".op",".end"]

def wiper(tip,q,load):
    rth=100000*q*(1-q)
    return (q*tip*load+VBIAS*rth)/(load+rth)

def tip_current(tip,q):
    if q==1:return tip/100000+(tip-VBIAS)/150000
    return (tip-wiper(tip,q,150000))/(100000*(1-q))

def reference(mask,level,cv,source):
    groups=[];active=None
    for j,p in enumerate(mask):
        if p or active is None:
            active={"driver":STIM[j] if p else 0.,"impedance":source if p else 0.,"members":[]};groups.append(active)
        active["members"].append(j)
    tips=[0.]*4
    for g in groups:
        i0=sum(tip_current(0.,cv[j]) for j in g["members"]);i1=sum(tip_current(1.,cv[j]) for j in g["members"])
        v=(g["driver"]-g["impedance"]*i0)/(1+g["impedance"]*(i1-i0))
        for j in g["members"]:tips[j]=v
    return tips+[wiper(5.,q,75000) for q in level]+[wiper(tips[j],cv[j],150000) for j in range(4)]

def run(lines):
    r=subprocess.run([sys.executable,"-m","scripts.check_len_vca4_cv_panel","--worker"],input=json.dumps(lines),
        text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(r.stdout)

def measure(directory):
    topology(directory);rows=[]
    for mask,(level,cv),source in itertools.product(MASKS,SETTINGS,SOURCES):
        expected=reference(mask,level,cv,source);actual=run(deck(mask,level,cv,source))["values"]
        err=float(np.max(abs(np.asarray(actual)-expected)))
        rows.append({"patched":mask,"level_fixed_fractions":level,"cv_fixed_fractions":cv,"source_ohm":source,
                      "actual_v":actual,"ideal_v":expected,"max_error_v":err,"pass":err<=LIMIT})
    args=(MASKS[-1],*SETTINGS[1],1000.)
    neg=float(np.max(abs(np.asarray(run(deck(*args,wrong=True))["values"])-reference(*args))))
    return {"scope":"actual_original_quad_VCA_passive_CV_level_panel_ideal_bias_ports","probes":PROBES,
            "forced_reference_v":5.,"forced_bias_v":VBIAS,"stimuli_v":STIM,"rows":rows,
            "observations":len(rows)*len(PROBES),"limit_v":LIMIT,
            "negative_control":{"wrong_channel_2_load_max_error_v":neg,"refused":neg>LIMIT},
            "actual_LM4040_qualified":False,"actual_pot_curve_qualified":False,"actual_jack_contacts_qualified":False,
            "actual_SSI2164_gain_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original directory.")
