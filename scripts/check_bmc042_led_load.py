"""BMC042 output and LED current budget, forced buffer output."""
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
LEVELS=(0.,.5,1.,2.5,5.)
DROPS=(1.5,2.,3.)
LOADS=(1000.,10000.,100000.)
LIMIT=1e-10
PROBES=("out","i(vbuf)")
def reference(v,drop,load):
    out=v*load/(1000+load);led=max(v-drop,0.)/1000
    return [out,-(v/(1000+load)+led)],led
def deck(v,drop,load,mutant=False):
    lines=["BMC042 forced buffer output current budget",f"Vbuf buf 0 {v}","Rseries buf out 1k",f"Rload out 0 {load}",
           "Rled buf led "+("100"if mutant else"1k")]
    if v>drop:lines.append(f"Vled led 0 {drop}")
    return lines+[".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for v,drop,load in itertools.product(LEVELS,DROPS,LOADS):
        want,led=reference(v,drop,load);got=run(deck(v,drop,load));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"forced_buffer_v":v,"hypothetical_LED_drop_v":drop,"load_ohm":load,"expected":want,"actual":got,
                     "calculated_LED_branch_a":led,"max_error":err,"pass":err<=LIMIT})
    want,_=reference(5.,2.,10000.);bad=run(deck(5.,2.,10000.,True));error=abs(want[1]-bad[1])
    if error<=LIMIT:raise ValueError("Wrong LED series resistor escaped")
    return {"scope":"BMC042_conditional_forced_output_LED_load_current_budget",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit":LIMIT,"wrong_LED_resistor_current_error_a":error,"max_imposed_total_output_current_a":max(-q["actual"][1]for q in rows),
            "actual_LED_forward_voltage_TL072_compliance_or_current_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
