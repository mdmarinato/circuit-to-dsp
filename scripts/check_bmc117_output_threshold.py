"""Source output comparator threshold under imposed PIC/rail/receiver conditions."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-9
def ref(vdd,load):
    bottom=100000. if load is None else 1/(1/100000+1/load)
    return vdd*bottom/(100000+bottom)
def classify(v,threshold):
    return "tie_unknown" if abs(v-threshold)<=LIMIT else ("positive" if v>threshold else "negative")
def deck(vdd,load,drive):
    d=["BMC117 visible comparator threshold with imposed rails",f"Vdd vdd 0 {vdd}",f"Vpic pic 0 {drive}",
       "Rtop vdd ref 100k","Rbottom ref 0 100k"]
    if load is not None:d.append(f"Rload ref 0 {load}")
    return d+[".op",".end"]
def measure():
    rows=[]
    for vdd,load,drive in itertools.product((4.5,5.,5.5),(None,100000.,1000000.),(0.,1.,2.,2.5,3.,4.,5.)):
        w=ref(vdd,load);a,vin=spice(deck(vdd,load,drive),("ref","pic"));err=max(abs(a-w),abs(vin-drive))
        r=classify(vin,a);c=classify(drive,w)
        rows.append({"forced_vdd_v":vdd,"imposed_threshold_input_ohm":load,"forced_pic_output_v":drive,"actual_threshold_v":a,
                     "reference_threshold_v":w,"error_v":err,"ideal_decision":r,"numeric_pass":err<=LIMIT and r==c,
                     "forced_pic_output_above_vdd":drive>vdd})
    return {"scope":"BMC117_original_shared_5V_comparator_divider_forced_signal_and_receivers",
            "rows":rows,"passes":sum(r["numeric_pass"]for r in rows),"limit_v":LIMIT,
            "tie_refusals":sum(r["ideal_decision"]=="tie_unknown"for r in rows),
            "above_vdd_refusals":sum(r["forced_pic_output_above_vdd"]for r in rows),
            "actual_TL074_comparator_offset_recovery_and_PIC_output_drive_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
