"""Original BMC030 square and gate comparator threshold divider loads."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc030_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
RAILS=(12.,15.)
FRACTIONS=(0.,.1,.25,.5,.75,.9,1.)
# Comparator input loads are explicit hypothetical probe conditions.
LOADS=(1e6,1e7,1e9)
PROBES=("square","gate","gpot")
LIMIT=1e-8
def deck(rail,frac,load,mutant=False):
    return ["BMC030 visible threshold divider with imposed comparator input loading",f"Vrail vp 0 {rail}",
            "Rsqtop vp square 100k","Rsqbottom square 0 1k",
            "Rgatefeed vp gpot "+("1k"if mutant else"100k"),segment("gtop","gpot","gate",(1-frac)*100000),
            segment("gbottom","gate","0",frac*100000),f"Rloadsq square 0 {load}",f"Rloadgate gate 0 {load}",".op",".end"]
def reference(rail,frac,load):
    bottom=1000*load/(1000+load);sq=rail*bottom/(100000+bottom)
    gbot=100000*frac;effective=gbot*load/(gbot+load)
    upper=100000+100000*(1-frac);current=rail/(upper+effective)
    return [sq,current*effective,rail-current*100000]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for rail,frac,load in itertools.product(RAILS,FRACTIONS,LOADS):
        want=reference(rail,frac,load);a=run(deck(rail,frac,load));err=max(abs(x-y)for x,y in zip(a,want))
        rows.append({"forced_rail_v":rail,"gate_electrical_fraction_from_ground":frac,"imposed_comparator_input_ohm":load,
                     "expected":want,"actual":a,"error_v":err,"pass":err<=LIMIT})
    bad=run(deck(12.,1.,1e7,True));err=abs(bad[1]-reference(12.,1.,1e7)[1])
    if err<=LIMIT:raise ValueError("Wrong gate threshold resistor escaped")
    return {"scope":"BMC030_visible_square_gate_DC_threshold_dividers_forced_supply_and_input_loads",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"probes":PROBES,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"limit_v":LIMIT,"gate_upper_mutation_error_v":err,
            "unloaded_square_threshold_v":[r/101 for r in RAILS],"author_approximate_square_threshold_v":[r/100 for r in RAILS],
            "unloaded_gate_maximum_v":[r/2 for r in RAILS],"actual_amplifier_input_current_or_comparator_switching_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
