"""Both original input capacitors under normalled or independent drive."""
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
RATE=48000
FRAMES=2048
C=1e-8
R=100000.
LIMIT=3e-5
def stimulus(a,hold):
    x=np.zeros(FRAMES);x[1:hold+1]=a
    return x
def one(x,rs,n):
    total=R+n*rs;tau=total*C;dt=1/RATE;k=-math.expm1(-dt/tau);cap=0.;a=np.zeros(len(x))
    for j in range(1,len(x)):
        slope=(x[j]-x[j-1])/dt
        cap=(1-k)*cap+k*x[j-1]+slope*(dt-tau*k)
        a[j]=(x[j]-cap)*R/total
    return a
def reference(x,rs,normal):
    return np.column_stack((one(x,rs,2),one(x,rs,2)))if normal else np.column_stack((one(x,rs,1),one(-.5*x,rs,1)))
def deck(rs,normal):
    lines=[".netlist"]
    if rs:lines.append(f"Rsrc1 in source1 {rs}");n1="source1"
    else:n1="in"
    if normal:n2=n1
    else:
        lines.append("Epatch other 0 in 0 -0.5")
        if rs:lines.append(f"Rsrc2 other source2 {rs}");n2="source2"
        else:n2="other"
    return "\n".join(lines+[f"C1 {n1} edge1 10n",f"C2 {n2} edge2 10n","R1 edge1 0 100k","R2 edge2 0 100k",
        "Vp vp 0 DC 12","Vn vn 0 DC -12","Rtp vp thp 100k","Rbp thp 0 1k","Rtn vn thn 100k","Rbn thn 0 1k",".end",""])
def measure():
    rows=[]
    for normal,rs,amp,hold in itertools.product((False,True),(0.,1000.,10000.),(1.,5.),(64,480)):
        x=stimulus(amp,hold);w=reference(x,rs,normal);_,_,g=diode_probes(deck(rs,normal),x,RATE,("edge1","edge2","thp","thn"),sweep=False)
        a=np.column_stack((g["edge1"],g["edge2"]));err=float(np.max(abs(a-w)))
        rises=[int(np.count_nonzero(a[:,j]>g["thp"]))for j in range(2)]
        falls=[int(np.count_nonzero(a[:,j]<g["thn"]))for j in range(2)]
        rows.append({"normalled_IN2":normal,"imposed_source_ohm_each":rs,"imposed_amplitude_v":amp,"hold_samples":hold,
                     "max_error_v":err,"numeric_pass":err<=LIMIT,"rise_above_threshold_samples":rises,"fall_below_threshold_samples":falls,
                     "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC069_two_input_RC_normal_and_patched_under_forced_sources",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,"frames_per_case":FRAMES,
        "actual_comparator_pulse_width_jack_contacts_and_mutual_source_loading_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
