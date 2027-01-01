"""Original BMC042 PWM RC and buffered output conditional AC transfer."""
import argparse
import itertools
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
SOURCES=(0.,100.,1000.)
LOADS=(10000.,100000.,1000000.)
FREQS=(1,10,20,48,100,1000,5000,10000,20000)
A=1e6
LIMIT=1e-7
PROBES=("held","buffer","out")
def deck(rs,load,mutant=False):
    return "\n".join([".netlist","Vstim src 0 AC 1",segment("source","src","PWM",rs),"Rfilter PWM held "+("3.3k"if mutant else"33k"),
                       "Cfilter held 0 .1u",f"Ebuffer buffer 0 held buffer {A}","Rseries buffer out 1k",f"Rload out 0 {load}",".end",""])
def reference(rs,load,hz):
    held=1/(1+2j*math.pi*hz*(33000+rs)*1e-7);buf=held*A/(A+1)
    return held,buf,buf*load/(1000+load)
def measure(directory):
    d=pinned(directory);conditions=list(itertools.product(SOURCES,LOADS))
    a=ac_responses({str(i):deck(*c)for i,c in enumerate(conditions)},FREQS,probes=PROBES);rows=[]
    for i,(rs,l)in enumerate(conditions):
        for hz,got in zip(FREQS,a[str(i)]):
            want=reference(rs,l,hz);err=max(abs(x-y)for x,y in zip(got,want))
            rows.append({"hypothetical_PWM_source_resistance_ohm":rs,"load_ohm":l,"frequency_hz":hz,
                         "actual":[[z.real,z.imag]for z in got],"expected":[[z.real,z.imag]for z in want],
                         "max_error":float(err),"pass":err<=LIMIT})
    bad=ac_responses({"wrong":deck(0.,10000.,True)},(100,),probes=PROBES)["wrong"][0]
    err=abs(bad[-1]-reference(0.,10000.,100)[-1])
    if err<=LIMIT:raise ValueError("Wrong PWM filter resistor escaped")
    return {"scope":"BMC042_conditional_PWM_RC_and_finite_ideal_buffer_AC_magnitude",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(q["pass"]for q in rows),
            "limit":LIMIT,"ideal_time_constant_s":33000*1e-7,"ideal_unloaded_corner_hz":1/(2*math.pi*33000*1e-7),
            "wrong_Rfilter_error":float(err),"actual_PWM_rate_source_impedance_and_LED_loading_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
