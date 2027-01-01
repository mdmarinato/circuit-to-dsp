"""Generic conditional Schottky clamps, not fitted PIC input protection."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
def ref(raw,vf,rd,leak):
    openv=raw-1000*leak
    if openv>5+vf:return (raw/1000+(5+vf)/rd-leak)/(1/1000+1/rd)
    if openv<-vf:return (raw/1000-vf/rd-leak)/(1/1000+1/rd)
    return openv
def deck(raw,vf,rd,leak):
    return ["BMC116 conditional ADC clamp generic linear branch law",f"Vraw raw 0 {raw}","V5 v5 0 5","Rseries raw adc 1k",
        f"Bhigh adc v5 I=max((v(adc,v5)-{vf})/{rd},0)",
        f"Blow 0 adc I=max((-v(adc)-{vf})/{rd},0)",f"Ileak adc 0 {leak}",".op",".end"]
def measure():
    rows=[]
    for raw,(vf,rd),leak in itertools.product((-8.,-3.,-.5,0.,2.5,5.,5.5,8.,13.5),((.2,20.),(.35,100.)),(-1e-6,0.,1e-6)):
        w=ref(raw,vf,rd,leak);a=spice(deck(raw,vf,rd,leak),("adc",))[0];err=abs(a-w)
        rows.append({"imposed_raw_v":raw,"generic_forward_v":vf,"generic_slope_ohm":rd,"forced_pin_sink_a":leak,
             "actual_adc_v":a,"expected_adc_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
             "inside_nominal_0to5":0<=w<=5,"inside_candidate_abs_max_voltage":-.3<=w<=5.3})
    return {"scope":"BMC116_generic_external_clamp_with_forced_raw_and_leakage_no_internal_clamp",
       "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
       "nominal_range_refusals":sum(not q["inside_nominal_0to5"]for q in rows),"absolute_voltage_boundary_refusals":sum(not q["inside_candidate_abs_max_voltage"]for q in rows),
       "candidate_abs_max_v_at_5v":[-.3,5.3],"actual_fitted_schottky_pic_internal_protection_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
