"""BMC032 loaded blend with forced dry/wet sources and literal 220k feedback."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
STATES=(False,True)
FRACTIONS=(0.,.25,.5,.75,1.)
DRIVES=((1.,0.),(0.,1.),(1.,1.),(1.,-1.))
LOADS=(10000.,100000.)
A=1e9
LIMIT=1e-7
PROBES=("dryend","wetend","mix","out")
def deck(invert,p,dry,wet,load,mutant=False):
    return ["BMC032 visible blend with forced input and filter signal",f"Vdry dry 0 {dry}",f"Vwet wet 0 {wet}",
            "Rinv wet invminus 100k","Rinvfb invert invminus 100k",f"Einv invert 0 0 invminus {A}",
            "Rdry dry dryend 100k","Rwet "+("invert"if invert else"wet")+" wetend 100k",
            segment("potdry","dryend","0",p*100000),segment("potwet","wetend","0",(1-p)*100000),
            "Rmixdry dryend minus 100k","Rmixwet wetend minus 100k","Rfb mix minus "+("200k"if mutant else"220k"),
            f"Emix mix 0 0 minus {A}","Rout mix out 1k",f"Rload out 0 {load}",".op",".end"]
def reference(invert,p,dry,wet,load):
    # Ideal virtual ground loads each grounded-wiper pot segment in parallel with 100k.
    rd=p*100000;rw=(1-p)*100000
    zd=rd*100000/(rd+100000);zw=rw*100000/(rw+100000)
    d=dry*zd/(100000+zd);w=(-wet if invert else wet)*zw/(100000+zw)
    mix=-2.2*(d+w)
    return [d,w,mix,mix*load/(1000+load)]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory):
    d=pinned(directory);rows=[]
    for inv,p,(dry,wet),load in itertools.product(STATES,FRACTIONS,DRIVES,LOADS):
        want=reference(inv,p,dry,wet,load);got=run(deck(inv,p,dry,wet,load));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"wet_inverted":inv,"blend_electrical_fraction_from_dry_ground":p,"forced_dry_wet_v":[dry,wet],"load_ohm":load,
                     "expected":want,"actual":got,"error_v":err,"pass":err<=LIMIT})
    want=reference(False,.5,1.,1.,10000.);bad=run(deck(False,.5,1.,1.,10000.,True));err=abs(want[-1]-bad[-1])
    if err<=LIMIT:raise ValueError("Rounded 200k feedback mutation escaped")
    return {"scope":"BMC032_loaded_grounded_wiper_blend_and_inversion_forced_signal_boundary",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit_v":LIMIT,"wrong_200k_feedback_error_v":err,"ideal_unloaded_endpoint_gain_magnitude":2.2/3,
            "ideal_equal_same_sign_midpoint_mix_gain_magnitude":1.1,
            "actual_pot_curve_and_switch_or_filter_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
