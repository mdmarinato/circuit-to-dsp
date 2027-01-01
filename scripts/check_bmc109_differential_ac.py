"""Independent forced-collector AC path with both original coupling capacitors."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
A=100000.
LIMIT=1e-7
FREQS=(.1,.3,1.,3.,10.,20.,100.,440.,1000.,5000.,20000.,40000.)
DRIVES=((1,0),(0,1),(1,1),(1,-1))
PROBES=("coupleda","coupledb","plus","minus","out")
def reference(a,b,f):
    zc=1/(2j*math.pi*f*1e-5);z=10000+zc
    plus=100000*b/(100000+z)
    out=A*100000*(b-a)/(100000+(1+A)*z)
    minus=plus-out/A
    ca=a-(a-minus)*zc/z;cb=b-(b-plus)*zc/z
    return [ca,cb,plus,minus,out]
def deck(a,b,wrong=False):
    lines=[".netlist",f"Ea ca 0 in 0 {a}",f"Eb cb 0 in 0 {b}",
        f"Ca ca coupleda {'1u' if wrong else '10u'}","Cb cb coupledb 10u",
        "Ra coupleda minus 10k","Rb coupledb plus 10k","Rplus plus 0 100k","Rfb out minus 100k",
        "Gamp 0 internal plus minus 1",f"Ramp internal 0 {A}","Eout out 0 internal 0 1"]
    return "\n".join(lines+[".end",""])
def measure():
    g=ac_responses({str(i):deck(*p)for i,p in enumerate(DRIVES)},FREQS,probes=PROBES)
    rows=[]
    for i,p in enumerate(DRIVES):
        for f,a in zip(FREQS,g[str(i)]):
            w=reference(*p,f);err=max(abs(x-y)for x,y in zip(a,w))
            rows.append({"drive_pair":p,"frequency_hz":f,"actual":[[x.real,x.imag]for x in a],
                "expected":[[x.real,x.imag]for x in w],"error_v_per_v":err,"numeric_pass":err<=LIMIT})
    wrong=ac_responses({"wrong":deck(1,1,True)},(1.,),probes=PROBES)["wrong"][0][-1]
    return {"scope":"BMC109_forced_collector_AC_differential_memoryless_gain_original_coupling",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v_per_v":LIMIT,
        "common_mode_null_max":max(abs(complex(*q["actual"][-1]))for q in rows if q["drive_pair"]==(1,1)),
        "wrong_cap_common_mode_leak_v_per_v":abs(wrong),
        "actual_collector_impedance_capacitor_bias_and_TL074_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
