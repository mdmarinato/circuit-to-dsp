"""Compare two source-described sample tap positions under imposed load."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice,A,LIMIT
TAPS=("drawing_before_D_resistor","prose_after_D_resistor")
FRACTIONS=(0.,.1,.5,.9,1.)
DIRECT_LOADS=(None,10000.,100000.)
TAP_LOADS=(None,10000.,100000.)
PROBES=("vw","buf","D","tap")
def conductance(r):return 0 if r is None else 1/r
def reference(pos,f,dl,tl):
    w=5*f;b=w*A/(A+1)
    after=pos==TAPS[1]
    direct=b/(1+1000*(conductance(dl)+(conductance(tl)if after else 0)))
    return [w,b,direct,direct if after else b]
def deck(pos,f,dl,tl):
    lines=["BMC050 conditional tap loads","V5 five 0 5",segment("vtop","five","vw",100000*(1-f)),
           segment("vbot","vw","0",100000*f),f"Ebuf buf 0 vw buf {A}","Rd buf D 1k",
           f"Etap tap 0 {'D'if pos==TAPS[1] else 'buf'} 0 1"]
    if dl is not None:lines.append(f"Rdl D 0 {dl}")
    if tl is not None:lines.append(f"Rtl {'D'if pos==TAPS[1] else 'buf'} 0 {tl}")
    return lines+[".op",".end"]
def measure():
    rows=[]
    for pos,f,dl,tl in itertools.product(TAPS,FRACTIONS,DIRECT_LOADS,TAP_LOADS):
        expected=reference(pos,f,dl,tl);actual=spice(deck(pos,f,dl,tl),PROBES)
        err=max(abs(a-b)for a,b in zip(expected,actual))
        rows.append({"source_tap":pos,"voltage_electrical_fraction":f,"direct_load_ohm":dl,"imposed_sample_tap_load_ohm":tl,
                     "expected_v":expected,"actual_v":actual,"max_error_v":err,"pass":err<=LIMIT})
    example=[q for q in rows if q["voltage_electrical_fraction"]==1 and q["direct_load_ohm"]==10000 and q["imposed_sample_tap_load_ohm"] is None]
    return {"scope":"BMC050_two_source_tap_hypotheses_with_finite_ideal_buffer_and_imposed_resistive_loads",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,"max_knob_10k_load_sample_tap_difference_v":abs(example[0]["actual_v"][3]-example[1]["actual_v"][3]),
            "actual_sample_tap":None,"actual_TL072_output_and_CD4066_loading_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
