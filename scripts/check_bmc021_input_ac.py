"""Conditional BMC021 input AC-coupled summing stage with external bias load."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses

DRIVES=((1.,0.),(0.,1.),(1.,-.5))
RESISTANCES=((0.,0.),(1000.,1000.),(10000.,1000.))
FRACTIONS=(0.,.25,.5,.75,1.)
FREQS=(1,5,10,20,100,1000,10000,20000)
A=1e6
LIMIT=1e-5

def deck(drive,rs,fraction,*,omit_cap=False):
    audio,bias=drive;ra,rb=rs
    lines=[".netlist",
           f"Va stim 0 AC {abs(audio)} {180 if audio<0 else 0}",
           f"Vb bst 0 AC {abs(bias)} {180 if bias<0 else 0}",
           segment("asrc","stim","jack",ra),segment("bsrc","bst","btop",rb),
           "Rshunt jack 0 100k",
           "Vuncoupled jack ac 0"if omit_cap else "Cin jack ac .1u",
           "Ra ac minus 100k",
           segment("bpotupper","btop","bw",(1-fraction)*100000),
           segment("bpotlower","bw","0",fraction*100000),
           "Rb bw minus 200k","Rm 0 minus 200k","Rf sum minus 100k",
           f"Esum sum 0 0 minus {A:.17g}",".end",""]
    return "\n".join(lines)

def reference(drive,rs,fraction,hz):
    va,vb=drive;ra,rb=rs
    z=100000+1/(2j*np.pi*hz*1e-7)
    parallel=100000*z/(100000+z)
    jack=va*parallel/(ra+parallel)
    # External bias source series resistance and loaded linear electrical fraction.
    lower=100000*fraction;upper=100000*(1-fraction)+rb
    vt=vb*lower/(lower+upper);rth=lower*upper/(lower+upper)
    return -100000*(jack/z+vt/(rth+200000))

def measure(directory):
    d=pinned(directory);conditions=list(itertools.product(DRIVES,RESISTANCES,FRACTIONS))
    a=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=("sum","minus"))
    rows=[]
    for i,(drive,rs,p)in enumerate(conditions):
        for hz,(out,minus)in zip(FREQS,a[str(i)]):
            want=reference(drive,rs,p,hz);err=max(abs(out-want),abs(minus))
            rows.append({"drive":drive,"source_resistance_ohm":rs,"external_bias_electrical_fraction":p,"frequency_hz":hz,
                         "actual_sum":[out.real,out.imag],"virtual_ground":[minus.real,minus.imag],
                         "expected":[want.real,want.imag],"error":float(err),"pass":err<=LIMIT})
    mutant=ac_responses({"wrong":deck((1.,0.),(10000.,1000.),.5,omit_cap=True)},(5,),probes=("sum","minus"))["wrong"][0][0]
    error=abs(mutant-reference((1.,0.),(10000.,1000.),.5,5))
    if error<=LIMIT:raise ValueError("Missing original coupling capacitor escaped")
    return {"scope":"BMC021_conditional_ideal_input_AC_sum_with_loaded_bias_pot",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(r["pass"]for r in rows),
            "limit":LIMIT,"finite_hypothetical_gain":A,"missing_cap_mutation_error":float(error),
            "actual_pot_curve_or_opamp_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
