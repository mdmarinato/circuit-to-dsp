"""BMC066 simultaneous six loaded outputs, four input jack states."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
MASKS=tuple(itertools.product((False,True),repeat=2))
DRIVES=((-5.,3.),(.25,-.8),(5.,-5.))
SOURCE=((0.,0.),(1000.,1000.),(10000.,2000.))
LOADS=((10000.,10000.,10000.,10000.,10000.,10000.),
       (1000.,10000.,100000.,2000.,50000.,1000000.),
       (100000.,1000.,1000000.,10000.,2000.,5000.))
A=1e9
LIMIT=1e-7
PROBES=("in1","in2","buf1","buf2","out1a","out1b","out1c","out2a","out2b","out2c")
def deck(mask,drive,rs,loads,mutant=False):
    lines=["BMC066 original visible raw-input normal and six outputs","Rinput1 in1 0 100k","Rinput2 in2 0 100k"]
    for i,(patched,v,r)in enumerate(zip(mask,drive,rs),1):
        if patched:lines += [f"Vsource{i} src{i} 0 {v}",segment(f"source{i}",f"src{i}",f"in{i}",r)]
        elif i==2:lines.append("Vnormal in2 "+("buf1"if mutant else"in1")+" 0")
    for i in (1,2):lines.append(f"Ebuf{i} buf{i} 0 in{i} buf{i} {A}")
    for j,name in enumerate(PROBES[4:]):
        ch=1 if j<3 else 2
        lines += [f"Rseries{j} buf{ch} {name} 1k",f"Rload{j} {name} 0 {loads[j]}"]
    return lines+[".op",".end"]
def reference(mask,drive,rs,loads):
    z1=100000 if mask[1] else 50000
    v1=drive[0]*z1/(z1+rs[0])if mask[0]else 0.
    v2=drive[1]*100000/(100000+rs[1])if mask[1]else v1
    buf=[v1*A/(A+1),v2*A/(A+1)]
    return [v1,v2,*buf,*[buf[i//3]*l/(1000+l)for i,l in enumerate(loads)]]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for mask,drive,rs,loads in itertools.product(MASKS,DRIVES,SOURCE,LOADS):
        want=reference(mask,drive,rs,loads);got=run(deck(mask,drive,rs,loads));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"patched_inputs":mask,"forced_input_v":drive,"source_resistance_ohm":rs,"six_output_loads_ohm":loads,
                     "expected":want,"actual":got,"max_error_v":err,"pass":err<=LIMIT})
    mask=(True,False);drive=(5.,0.);rs=(10000.,0.);loads=LOADS[0]
    want=reference(mask,drive,rs,loads);bad=run(deck(mask,drive,rs,loads,True));err=max(abs(x-y)for x,y in zip(want,bad))
    if err<=LIMIT:raise ValueError("Incorrect buffered normalization escaped")
    return {"scope":"BMC066_visible_dual_triple_buffer_four_jack_states_conditional_finite_DC",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_v":LIMIT,"incorrect_buffered_normal_error_v":err,"raw_normal_input_equivalent_ohm":50000,
            "patched_input_equivalent_ohm":100000,"actual_jack_and_TL072_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
