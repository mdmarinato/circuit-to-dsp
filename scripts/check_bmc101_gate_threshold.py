"""Literal BMC101 gate threshold pot and forced input loading."""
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
from scripts.check_super_vcas_slider_cv import segment
RAILS=(12.,15.)
FRACTIONS=(0.,.1,.25,.5,.75,1.)
LOADS=(None,100000.,1000000.)
LIMIT=1e-7

def reference(rail,fraction,load):
    lower=100000*fraction
    effective=lower if load is None else lower*load/(lower+load)
    return rail*effective/(1000000+(100000-lower)+effective)

def deck(rail,fraction,load):
    return ["BMC101 passive gate threshold",f"Vrail vp 0 {rail}","Rfeed vp top 1Meg",
        segment("upper","top","wiper",(1-fraction)*100000),segment("lower","wiper","0",fraction*100000),
        *([] if load is None else [f"Rload wiper 0 {load}"]),".op",".end"]

def spice(rail,fraction,load):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES=('wiper',);print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(deck(rail,fraction,load)),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"][0]

def measure(directory):
    d=pinned(directory);rows=[]
    for rail,fraction,load in itertools.product(RAILS,FRACTIONS,LOADS):
        want=reference(rail,fraction,load);got=spice(rail,fraction,load);err=abs(got-want)
        rows.append({"forced_local_rail_v":rail,"electrical_fraction":fraction,"imposed_wiper_load_ohm":load,
                     "expected_threshold_v":want,"actual_threshold_v":got,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC101_original_passive_gate_threshold_conditional_imposed_wiper_load",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(r["pass"]for r in rows),
            "limit_v":LIMIT,"unloaded_endpoint_ratio":1/11,"actual_TL074_comparator_or_pot_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
