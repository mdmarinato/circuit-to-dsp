"""BMC030 square/gate divider forced comparator levels and diode branch."""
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
RAILS=(12.,15.)
FRACTIONS=(.8,.9,1.)
SIGNS=(-1,1)
LOADS=(10000.,100000.)
DROPS=(.4,.6,.8)
PROBES=("sq","gate")
LIMIT=1e-8
def series(rail):return 1200 if rail==12 else 1500
def reference(rail,v,load,drop):
    shunt=1000*load/(1000+load);factor=shunt/(series(rail)+shunt)
    return [v*factor,max(0.,v-drop)*factor]
def deck(rail,v,load,drop,mutant=False):
    s=1200 if mutant else series(rail)
    lines=["BMC030 forced comparator signal levels and optional rail variant",f"Vsquare sqamp 0 {v}",
           f"Rsqseries sqamp sq {s}","Rsqshunt sq 0 1k",f"Rsqload sq 0 {load}",
           f"Vgate gateamp 0 {v}",f"RgateSeries diodek gate {s}","RgateShunt gate 0 1k",f"RgateLoad gate 0 {load}"]
    if v>drop:lines.append(f"Vforced gateamp diodek {drop}")
    return lines+[".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for rail,frac,sign,load,drop in itertools.product(RAILS,FRACTIONS,SIGNS,LOADS,DROPS):
        v=sign*rail*frac;want=reference(rail,v,load,drop);got=run(deck(rail,v,load,drop));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"rail_variant_v":rail,"forced_comparator_output_v":v,"load_ohm":load,"hypothetical_gate_diode_drop_v":drop,
                     "gate_branch_status":"forced_forward"if v>drop else"forced_open","expected":want,"actual":got,"error_v":err,"pass":err<=LIMIT})
    bad=run(deck(15.,15.,10000.,.6,True));error=abs(bad[0]-reference(15.,15.,10000.,.6)[0])
    if error<=LIMIT:raise ValueError("Omitted author 15V resistor substitution escaped")
    return {"scope":"BMC030_visible_square_gate_output_dividers_forced_comparator_levels",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"probes":PROBES,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"limit_v":LIMIT,"missing_15V_resistor_option_error_v":error,
            "unloaded_square_at_forced_rail_peak_v":[rail*1000/(series(rail)+1000)for rail in RAILS],
            "author_nominal_square_peak_v":5.0,"gate_drop_imposed_not_diode_model":True,"LED_current_loading_not_qualified":True,
            "actual_comparator_saturation_and_physical_output_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
