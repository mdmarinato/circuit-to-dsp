"""Conditional scan channel A/C state boundary; no invented 1N4148WS law."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_visual_ledger import measure as ledger
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("plusA","ampA","plusC","ampC")
DROP=.65 # explicit diagnostic condition, not vendor prediction
LIMIT=.01
BOUND=8.

def reference(vin,next_,last):
    closed=vin>next_+DROP
    pa=next_+DROP if closed else vin
    a=2*pa-vin;pc=a*100000/120000
    c=6*pc-5*last
    return closed,(pa,a,pc,c)

def deck(model,vin,next_,last,load,wrong=False):
    closed,_=reference(vin,next_,last)
    rows=["Conditional SCANNER channel A/C",f"Vin signal 0 {vin}",f"Vnext next 0 {next_}",f"Vlast last 0 {last}",
          "R16 signal minusA 100k","R17 ampA minusA 100k","R22 signal plusA 100k",
          "R18 last minusC 20k",f"R19 ampC minusC {'200k' if wrong else '100k'}","R21 ampA plusC 20k","R23 plusC 0 100k",
          "Vplus vp 0 12","Vminus vn 0 -12","XampA plusA minusA vp vn ampA TL074","XampC plusC minusC vp vn ampC TL074",
          f"Rforced ampC 0 {load}"]
    if closed:rows.append(f"Vforced_D7 plusA next {DROP}")
    return [*rows,*model.strip().splitlines(),".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_scanner_channel","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl074):
    ledger(directory);model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for c in itertools.product((0.,2.,4.,6.),(1.,3.),(0.,1.,3.),(10000,100000)):
        closed,want=reference(*c[:3]);actual=run(deck(model,*c));err=float(max(abs(np.asarray(actual["values"])-want)))
        guard=max(abs(want[1]),abs(want[3]))>BOUND
        rows.append({"forced_IN_NEXT_LAST_V":c[:3],"forced_raw_C_load_ohm":c[3],"D7_conditional_state":"clamped"if closed else "open",
                     "actual_V":actual["values"],"independent_V":want,"max_error_V":err,"ideal_linear_interval_exceeded":guard,
                     "pass":not guard and err<=LIMIT})
    c=(2.,3.,1.,100000);_,want=reference(*c[:3]);wrong=run(deck(model,*c,wrong=True));neg=float(max(abs(np.asarray(wrong["values"])-want)))
    if neg<=LIMIT:raise ValueError("Wrong channel feedback resistor escaped")
    return {"scope":"conditional_original_SCANNER_channel_translated_TL074_family_A_C_only","model_sha256":TL074_SHA,
            "D7_forced_drop_V_not_a_device_model":DROP,"linear_interval_abs_V":BOUND,"limit_V":LIMIT,"probes":PROBES,
            "cases":len(rows),"passes":sum(x["pass"]for x in rows),"rows":rows,"wrong_feedback_resistor_error_V":neg,
            "actual_D7_D6_LED_jack_and_TL074PW_grade_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact directory and TL074 model")
