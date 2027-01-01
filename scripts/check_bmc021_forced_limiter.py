"""BMC021 optional limiter forced drop branch, independent finite KCL."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned
DROPS=(5.5,5.8,6.1)
STIM=(-7.,-5.,-2.,-1.,0.,1.,2.,5.,7.)
A=1e6
LIMIT=1e-9
PROBES=("amp","out","minus")

def oracle(x,drop,load):
    # Independent forced state, never chooses the equality boundary.
    if abs(2*x)==drop:return None
    on=abs(2*x)>drop
    sign=-1 if x>0 else 1
    amp=(-2*x+sign*drop)/(2+4/A) if on else -2*x/(1+3/A)
    minus=-amp/A
    current=(abs(amp-minus)-drop)/200000 if on else 0.
    return (amp,amp*load/(load+1000),minus),on,current

def deck(x,drop,load,mutant=False):
    expect=oracle(x,drop,load)
    if expect is None:raise ValueError("Exact transition not selected")
    _,on,_=expect
    lines=["BMC021 forced optional output limiter (post-capacitor source boundary)",f"Vstim ac 0 {x}",
           "Rinput ac minus 100k","Rfeedback amp minus 200k",f"Eamp amp 0 0 minus {A}","Rseries amp out 1k",f"Rload out 0 {load}"]
    if on:
        lines += [f"Vdrop z minus {(-1 if x>0 else 1)*drop}","Rlim amp z "+("100k"if mutant else "200k")]
    return lines+[".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure(directory):
    d=pinned(directory);rows=[]
    for drop,load in itertools.product(DROPS,(10000.,100000.)):
        for v in (*STIM,-drop/2,drop/2):
            o=oracle(v,drop,load);r={"post_capacitor_forced_input_v":v,"imposed_total_drop_v":drop,"load_ohm":load}
            if o is None:r.update(status="refused_exact_transition")
            else:
                want,on,current=o;got=run(deck(v,drop,load));err=max(abs(a-b)for a,b in zip(got,want))
                if on and current<=0:raise ValueError("Forced branch inconsistent")
                r.update(status="forced_limiter_conducting"if on else"forced_limiter_open",expected=want,actual=got,imposed_branch_current_a=current,error_v=err,numeric_pass=err<=LIMIT)
            rows.append(r)
    want=oracle(5.,5.8,10000.)[0];bad=run(deck(5.,5.8,10000.,True));error=abs(want[1]-bad[1])
    if error<=LIMIT:raise ValueError("Wrong limiter resistor escaped")
    tested=[r for r in rows if "numeric_pass"in r]
    return {"scope":"BMC021_optional_output_limiter_forced_back_to_back_total_drop",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"tested":len(tested),"passes":sum(r["numeric_pass"]for r in tested),
            "transition_refusals":len(rows)-len(tested),"limit_v":LIMIT,"wrong_series_resistor_error_v":error,
            "imposed_total_drops_not_device_models":True,"actual_Zener_or_amplifier_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
