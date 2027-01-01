"""Conditional BMC042 comparator series diode and upper clamp forced branches."""
import argparse
import itertools
import json
import sys
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
RAILS=(4.8,5.,5.2)
LEVELS=(-12.,-5.,0.,5.,10.,12.,15.)
SERIES_DROPS=(.4,.6)
CLAMP_DROPS=(.2,.3)
LOAD=1e7
PROBES=("conditioned","v5")
LIMIT=1e-8
def oracle(v5,v,series,clamp):
    low=100000*LOAD/(100000+LOAD)
    if v==series:return None
    if v<series:return (0.,v5),"series_open",0.
    unclamped=(v-series)*low/(100000+low);ceiling=v5+clamp
    if unclamped==ceiling:return None
    if unclamped<ceiling:return (unclamped,v5),"series_forward_clamp_open",0.
    current=(v-series-ceiling)/100000-ceiling/low
    return (ceiling,v5),"series_and_clamp_forward",current
def deck(v5,v,series,clamp,mutant=False):
    ans=oracle(v5,v,series,clamp)
    if ans is None:raise ValueError("Exact forced transition refused")
    _,state,_=ans
    lines=["BMC042 forced comparator outputs and imposed diode drops",f"Vrail v5 0 {v5}",f"Vcomp comp 0 {v}",
           "Rseries diodeout conditioned 100k","Rpull conditioned 0 100k",f"Rinput conditioned 0 {LOAD}"]
    if state!="series_open":lines.append(f"Vforward comp diodeout {series}")
    if state=="series_and_clamp_forward"and not mutant:lines.append(f"Vclamp conditioned v5 {clamp}")
    return lines+[".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for v5,v,s,c in itertools.product(RAILS,LEVELS,SERIES_DROPS,CLAMP_DROPS):
        ans=oracle(v5,v,s,c)
        row={"forced_regulator_v":v5,"forced_comparator_output_v":v,"imposed_series_drop_v":s,"imposed_clamp_drop_v":c}
        if ans is None:row.update(status="refused_exact_transition")
        else:
            want,state,current=ans;got=run(deck(v5,v,s,c));err=max(abs(a-b)for a,b in zip(got,want))
            row.update(status=state,expected=want,actual=got,error_v=err,numeric_pass=err<=LIMIT,
                       calculated_clamp_current_a=current,conditioned_above_nominal_rail=got[0]>v5+LIMIT)
        rows.append(row)
    want=oracle(5.,15.,.6,.3)[0];bad=run(deck(5.,15.,.6,.3,True));err=abs(bad[0]-want[0])
    if err<=LIMIT:raise ValueError("Missing clamp mutation escaped")
    tested=[q for q in rows if "numeric_pass"in q]
    return {"scope":"BMC042_conditional_comparator_output_series_diode_pulldown_and_upper_clamp",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"tested":len(tested),
            "passes":sum(q["numeric_pass"]for q in tested),"exact_transition_refusals":len(rows)-len(tested),
            "above_nominal_rail_cases":sum(q["conditioned_above_nominal_rail"]for q in tested),"limit_v":LIMIT,
            "missing_clamp_mutation_error_v":err,"actual_diode_IV_PIC_input_maximum_or_rail_regulation_qualified":False,
            "imposed_drops_not_fitted_device_models":True,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
