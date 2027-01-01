"""Original collector balance trimpot under independently imposed sink currents."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-9
PAIRS=((0.,0.),(100e-6,100e-6),(100e-6,110e-6),(120e-6,100e-6),(80e-6,120e-6),
    (200e-6,300e-6),(1e-3,1e-3))
FRAC=(0.,.25,.5,.75,1.)
def reference(rail,ia,ib,f):
    return [rail-ia*(10000+2000*f),rail-ib*(12000-2000*f)]
def balance(ia,ib):
    if ia+ib==0:return None
    return (12000*ib-10000*ia)/(2000*(ia+ib))
def deck(rail,ia,ib,f):
    return ["BMC109 forced collector current balance",f"Vp vp 0 {rail}",
        f"Ra vp ca {10000+2000*f}",f"Rb vp cb {12000-2000*f}",f"Ia ca 0 {ia}",f"Ib cb 0 {ib}",".op",".end"]
def measure():
    rows=[];bounds=[]
    for rail,(ia,ib) in itertools.product((12.,15.),PAIRS):
        b=balance(ia,ib)
        bounds.append({"rail_v":rail,"forced_collector_a_a":ia,"forced_collector_b_a":ib,"equal_collector_voltage_fraction":b,
            "balance_identifiable":b is not None,"balance_in_track":b is not None and -1e-12<=b<=1+1e-12})
        for f in FRAC:
            w=reference(rail,ia,ib,f);g=spice(deck(rail,ia,ib,f),("ca","cb"))
            err=max(abs(x-y)for x,y in zip(w,g))
            rows.append({"rail_v":rail,"forced_collector_a_a":ia,"forced_collector_b_a":ib,"trim_fraction":f,
                "actual_v":g,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT})
    return {"scope":"BMC109_original_collector_resistance_budget_forced_sink_currents",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"balance_bounds":bounds,
        "no_unique_or_outside_track":sum(not q["balance_in_track"]for q in bounds),
        "actual_transistor_bias_and_square_wave_calibration_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
