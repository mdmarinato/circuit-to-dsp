"""Actual isolated TL074 wet differential stage forced port-impedance diagnostic."""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
SOURCE_R=(0,10,100,1000,10000)
STIMULI=((0.,0.),(.1,.1),(.1,-.1),(-.1,.1),(.05,0.))
LOAD=100000
RAIL=12
BOUND=8.
LIMIT=.05
PROBES=("plus","minus","wet","portplus","portminus")

def deck(model,r,vp,vm):
    return ["Original wet stage isolated forced external output port resistance",f"Vap apex 0 {vp:.17g}",f"Van amex 0 {vm:.17g}",
            f"Rsrcp apex portplus {r}"if r else "Vsrcp apex portplus 0",
            f"Rsrcm amex portminus {r}"if r else "Vsrcm amex portminus 0",
            "Rinputp portplus plus 10k","Rinputm portminus minus 10k","Rshunt portplus 0 2.2k",
            "Rfeedbackport portminus wet 2.2k","Cplus plus 0 470p","Cfeedback minus wet 470p",
            f"Vplus vp 0 {RAIL}",f"Vminus vn 0 {-RAIL}","Xwet plus minus vp vn wet TL074",f"Rload wet 0 {LOAD}",
            *model.strip().splitlines(),".op",".end"]

def nominal(r,vp,vm):
    if r==0:return None
    p=vp*2200/(2200+r)
    out=p+(2200/r)*(p-vm)
    return [p,p,out,p,p]

def run(lines):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_fx_wet_dc","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(q.stdout)

def measure(directory,model_path):
    t=topology(directory)
    if t["direct_resistive_DC_feedback_if_external_minus_is_ideal_forced_source"] or len(t["wet_channel_topology"])!=2:raise ValueError("Source literal topology not bound")
    original=model_bytes(model_path,TL074_SHA);model=translate_linear_poly(original)
    rows=[]
    for r,(vp,vm) in itertools.product(SOURCE_R,STIMULI):
        obs=run(deck(model,r,vp,vm));actual=obs["values"];want=nominal(r,vp,vm)
        err=None if want is None else abs(actual[2]-want[2])
        reason="no_direct_DC_feedback_at_ideal_forced_port" if want is None else "ideal_requested_output_outside_declared_linear_interval" if abs(want[2])>BOUND else None
        passed=reason is None and err<=LIMIT
        rows.append({"conditional_output_port_resistance_ohm":r,"forced_source_positive_V":vp,"forced_source_negative_V":vm,
                     "actual_V":actual,"ideal_V":want,"output_absolute_error_V":err,
                     "guard_refusal":reason,"pass":bool(passed),"warnings":obs["warnings"]})
    return {"scope":"actual_translated_TL074_wet_stage_forced_external_port_DC_sensitivity","model_sha256":TL074_SHA,
            "both_original_channels_same_literal_topology":True,"port_resistance_is_diagnostic_not_ABE_datasheet_value":True,
            "forced_rails_V":[-RAIL,RAIL],"explicit_wet_load_ohm":LOAD,"probes":PROBES,"linear_interval_V":BOUND,"output_error_limit_V":LIMIT,
            "rows":rows,"cases":len(rows),"passes":sum(x["pass"]for x in rows),
            "ideal_port_cases_refused":sum(x["guard_refusal"]=="no_direct_DC_feedback_at_ideal_forced_port"for x in rows),
            "actual_ABE_output_impedance_verified":False,"actual_DSP_output_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require original FX directory and pinned TL074 macro")
