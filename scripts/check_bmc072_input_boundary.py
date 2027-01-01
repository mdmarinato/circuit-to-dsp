"""Visible input diode/divider and both source threshold interpretations."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
def reference(rail,v,drop,rs):
    sense=max(v-drop,0.)*100000/(200000+rs)
    return [sense,rail/101]
def deck(rail,v,drop,rs):
    d=["BMC072 conditional input diode and source threshold",f"Vrail vp 0 {rail}",f"Vin in 0 {v}",
       "Rtop vp th 100k","Rbottom th 0 1k","Rshunt sense 0 100k"]
    if v>drop:d.extend([f"Vdrop in drive {drop}",f"Rsrcseries drive sense {100000+rs}"])
    return d+[".op",".end"]
def classify(a,b):
    return "unknown_tie"if abs(a-b)<=LIMIT else ("high"if a>b else "low")
def measure():
    rows=[]
    for rail,v,drop,rs in itertools.product((4.75,5.,5.25),(-12.,-5.,0.,.12,.3,.4,.6,.8,1.,5.,10.,12.),(.3,.7),(0.,1000.,10000.)):
        w=reference(rail,v,drop,rs);a=spice(deck(rail,v,drop,rs),("sense","th"))
        err=max(abs(p-q)for p,q in zip(w,a));drawn=classify(a[0],a[1]);prose=classify(a[0],.12);jack=classify(v,.12)
        rows.append({"forced_rail_v":rail,"external_input_v":v,"imposed_diode_drop_v":drop,"source_ohm":rs,
                     "actual_v":a,"expected_v":w,"error_v":err,"numeric_pass":err<=LIMIT,
                     "drawn_internal_threshold":drawn,"prose_internal_threshold":prose,"prose_external_threshold":jack,
                     "prose_vs_drawn_internal_differs":prose!=drawn,"prose_external_vs_drawn_internal_differs":jack!=drawn,
                     "sense_above_forced_supply":a[0]>rail})
    return {"scope":"BMC072_original_diode_divider_forced_drop_and_separate_source_threshold_meanings",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
            "internal_threshold_disagreements":sum(q["prose_vs_drawn_internal_differs"]for q in rows),
            "external_vs_drawn_disagreements":sum(q["prose_external_vs_drawn_internal_differs"]for q in rows),
            "above_supply_cases":sum(q["sense_above_forced_supply"]for q in rows),
            "actual_diode_IV_LM339_common_mode_threshold_and_input_protection_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
