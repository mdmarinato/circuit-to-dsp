"""BMC042 visible input divider and Loop/Time pull-down conditional DC."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
VRAILS=(4.8,5.,5.2)
VINPUTS=(0.,2.5,5.)
SOURCES=(0.,1000.,10000.)
STATES=((False,False),(False,True),(True,False),(True,True))
LOAD=1e7
LIMIT=1e-8
PROBES=("input","threshold","loop","time")
def deck(v5,x,rs,states,mutant=False):
    lines=["BMC042 forced regulated input and controls",f"Vreg v5 0 {v5}",f"Vstim src 0 {x}",
           segment("source","src","input",rs),"RinputPull input 0 100k",f"RinputLoad input 0 {LOAD}",
           "RthHigh v5 threshold 100k","RthLow threshold 0 100k",f"RthLoad threshold 0 {LOAD}",
           "Rloop loop 0 100k","Rtime time 0 100k"]
    for name,closed in zip(("loop","time"),states):
        if closed and not (mutant and name=="time"):lines.append(f"V{name} v5 {name} 0")
        lines.append(f"R{name}load {name} 0 {LOAD}")
    return lines+[".op",".end"]
def reference(v5,x,rs,states):
    low=100000*LOAD/(100000+LOAD)
    return [x*low/(rs+low),v5*low/(100000+low),v5 if states[0]else 0.,v5 if states[1]else 0.]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for v5,x,rs,states in itertools.product(VRAILS,VINPUTS,SOURCES,STATES):
        want=reference(v5,x,rs,states);got=run(deck(v5,x,rs,states));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"forced_regulated_v":v5,"forced_external_input_v":x,"source_resistance_ohm":rs,"closed_loop_time":states,
                     "expected":want,"actual":got,"error_v":err,"pass":err<=LIMIT})
    bad=run(deck(5.,2.5,1000.,(False,True),True));err=abs(bad[3]-reference(5.,2.5,1000.,(False,True))[3])
    if err<=LIMIT:raise ValueError("Missing time switch connection escaped")
    return {"scope":"BMC042_conditional_input_and_threshold_divider_and_Loop_Time_pulldowns",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_v":LIMIT,"imposed_input_resistance_ohm":LOAD,"unloaded_threshold_at_5V":2.5,
            "omitted_time_switch_error_v":err,"actual_comparator_switching_or_MCU_logic_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
