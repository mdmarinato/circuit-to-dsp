"""Conditional D6/output jack normal return; missing DC anchoring fails closed."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_visual_ledger import measure as ledger
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("tip","pre_diode","i(vraw)")
RAW=(-2.,0.,.65,2.,5.)
LOADS=(None,10000,100000,1000000)
DROP=.65
LIMIT=1e-9

def effective(normal_closed,load):
    branches=([100000]if normal_closed else [])+([load]if load is not None else [])
    return 1/sum(1/r for r in branches) if branches else None

def reference(raw,normal_closed,load):
    r=effective(normal_closed,load)
    if r is None:return None
    if raw<=DROP:return (0.,raw,0.)
    i=(raw-DROP)/(220+r)
    return (i*r,raw-220*i,-i)

def deck(raw,normal_closed,load,wrong=False):
    if effective(normal_closed,load)is None:raise ValueError("Unanchored conditional tip: no independent DC return")
    rows=["Conditional original SCANNER raw output and jack",f"Vraw raw 0 {raw}","R20 raw pre_diode 220"]
    if normal_closed or wrong:
        rows.extend(("Vnormal tip jack_normal 0","R24 jack_normal 0 100k"))
    else:rows.append("R24 jack_normal 0 100k")
    if load is not None:rows.append(f"Rload tip 0 {load}")
    if raw>DROP:rows.append(f"Vforced_D6 pre_diode tip {DROP}")
    return [*rows,".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    t=ledger(directory)
    if not t["jack_R24_connected_to_normal_not_tip"]:raise ValueError("Original visual return differs")
    rows=[];refusals=[]
    for raw,closed,load in itertools.product(RAW,(False,True),LOADS):
        want=reference(raw,closed,load)
        if want is None:
            try:deck(raw,closed,load)
            except ValueError as e:refusals.append({"forced_raw_amp_V":raw,"normal_closed":closed,"external_load_ohm":load,"reason":str(e)})
            else:raise ValueError("Unanchored condition escaped")
            continue
        o=run(deck(raw,closed,load));err=float(max(abs(np.asarray(o["values"])-want)))
        rows.append({"forced_raw_amp_V":raw,"normal_closed":closed,"external_load_ohm":load,
                     "D6_state":"forced_drop"if raw>DROP else "open","actual":o["values"],"independent":want,
                     "max_error":err,"pass":err<=LIMIT})
    c=(5.,False,100000)
    wrong=run(deck(*c,wrong=True));neg=float(max(abs(np.asarray(wrong["values"])-reference(*c))))
    if neg<.005:raise ValueError("Always-connected R24 mutation escaped")
    return {"scope":"conditional_SCANNER_D6_and_jack_normal_return_without_device_model","probes":PROBES,"limit":LIMIT,
            "D6_forced_drop_V_not_device_model":DROP,"cases":len(rows)+len(refusals),"measured_cases":len(rows),"passes":sum(r["pass"]for r in rows),
            "rows":rows,"unanchored_refusals":refusals,"wrong_always_connected_R24_error_V":neg,
            "actual_D6_LEDs_TL074_input_bias_and_physical_jack_state_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original source directory")
