"""Original BMC101 loaded bias, imposed current rather than invented capsule."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
RAILS=(12.,15.)
CURRENTS=(0.,10e-6,25e-6,50e-6,75e-6,100e-6,125e-6,150e-6,175e-6,200e-6,250e-6)
LIMIT=1e-7

def reference(rail,i):
    bias=(rail/33000-i)/(1/33000+1/100000)
    return [bias,bias-i*33000]

def deck(rail,i):
    return ["BMC101 forced capsule sink bias test",f"Vrail vp 0 {rail}","Rupper vp bias 33k","Rlower bias 0 100k",
            "Rfeed bias mic 33k","Cbulk bias 0 10u","Cbypass bias 0 .01u",f"Icapsule mic 0 {i}",".op",".end"]

def spice(rail,i):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES=('bias','mic');print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(deck(rail,i)),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure(directory):
    d=pinned(directory);rows=[]
    for rail,i in itertools.product(RAILS,CURRENTS):
        want=reference(rail,i)
        row={"forced_local_rail_v":rail,"imposed_sink_a":i,"expected_bias_and_mic_v":want}
        if want[1]<0:row.update(status="refused_negative_capsule_terminal")
        else:
            a=spice(rail,i);err=max(abs(x-y)for x,y in zip(a,want));row.update(status="conditional_current_sink",actual_bias_and_mic_v=a,max_error_v=err,passed=err<=LIMIT)
        rows.append(row)
    summary=[]
    for rail in RAILS:
        # Last possible nonnegative capsule terminal with an imposed sink.
        max_i=rail/(66000+33000*33000/100000)
        target_i=(rail-5)/33000-5/100000
        summary.append({"rail_v":rail,"open_circuit_bias_v":reference(rail,0)[0],"max_nonnegative_sink_a":max_i,
                        "minimum_bias_v_at_zero_capsule_terminal":reference(rail,max_i)[0],
                        "required_sink_for_exact_5v_bias_a":target_i,"exact_5v_bias_capsule_terminal_v":reference(rail,target_i)[1]})
    tested=[q for q in rows if "passed"in q]
    return {"scope":"BMC101_original_bias_divider_conditional_imposed_sink_DC",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"summary":summary,
            "tested":len(tested),"passes":sum(q["passed"]for q in tested),"polarity_refusals":len(rows)-len(tested),"limit_v":LIMIT,
            "actual_capsule_current_or_acoustic_response_qualified":False,"actual_local_supply_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
