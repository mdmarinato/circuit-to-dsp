"""Conditional BMC021 DC bias summing with real resistor-divider loading."""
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
from scripts.check_super_vcas_slider_cv import segment

F=(0.,.25,.5,.75,1.)
DRIVES=(-5.,0.,5.)
RS=(0.,10000.)
PROBES=("sum","minus","biasw","xbiasw")
A=1e6
LIMIT=1e-7

def deck(manual,external,drive,rs,mutant=False):
    return ["BMC021 isolated visible DC bias stage",
            "Vrailp vp 0 12","Vrailn vn 0 -12",f"Vexternal source 0 {drive}",
            segment("source","source","btop",rs),
            segment("manualupper","vp","biasw",(1-manual)*100000),
            segment("manuallower","biasw","vn",manual*100000),
            segment("externalupper","btop","xbiasw",(1-external)*100000),
            segment("externallower","xbiasw","0",external*100000),
            "Rmanual biasw minus "+("100k"if mutant else "200k"),"Rexternal xbiasw minus 200k",
            "Va jack 0 3","Rshunt jack 0 100k","Cin jack ac .1u","Ra ac minus 100k",
            "Rf sum minus 100k",f"Eamp sum 0 0 minus {A:.17g}",".op",".end"]

def reference(manual,external,drive,rs):
    vm=-12+24*manual;rm=100000*manual*(1-manual)
    lower=100000*external;upper=100000*(1-external)+rs
    ve=drive*lower/(lower+upper);re=lower*upper/(lower+upper)
    gm=1/(rm+200000);ge=1/(re+200000)
    ideal=-100000*(vm*gm+ve*ge)
    out=ideal/(1+(1+100000*(gm+ge))/A);minus=-out/A
    return [out,minus,vm+(minus-vm)*rm*gm,ve+(minus-ve)*re*ge]

def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    proc=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(proc.stdout)["values"]

def measure(directory):
    d=pinned(directory);rows=[]
    for m,e,v,rs in itertools.product(F,F,DRIVES,RS):
        want=reference(m,e,v,rs);got=run(deck(m,e,v,rs));err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"manual_electrical_fraction":m,"external_electrical_fraction":e,"external_drive_v":v,"external_source_ohm":rs,
                     "expected":want,"actual":got,"error_v":err,"pass":err<=LIMIT})
    want=reference(.75,.25,5.,10000.);bad=run(deck(.75,.25,5.,10000.,True));err=abs(want[0]-bad[0])
    if err<=LIMIT:raise ValueError("Wrong bias sum resistor escaped")
    return {"scope":"BMC021_conditional_DC_loaded_manual_and_external_bias_sum",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"probes":PROBES,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"limit_v":LIMIT,"wrong_manual_resistor_error_v":err,
            "forced_rails_v":[-12,12],"finite_hypothetical_gain":A,"actual_pot_or_amplifier_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
