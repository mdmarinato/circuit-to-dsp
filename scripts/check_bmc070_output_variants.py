"""Source output-series alternatives under forced comparator voltage and diode states."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
def ref(v,rs,drop,load):
    bottom=2200. if load is None else 1/(1/2200+1/load)
    i=max(0.,v-drop)/(rs+bottom)
    return [i*bottom,i,max(0.,v-1.7)/1000]
def deck(v,rs,drop,load):
    d=["BMC070 source-variant forced comparator output",f"Vcmp cmp 0 {v}","Rbottom out 0 2.2k"]
    if load is not None:d.append(f"Rload out 0 {load}")
    if v>drop:d.extend([f"Vdrop cmp anode {drop}",f"Rseries anode out {rs}",f"Eisense sigmA 0 anode out {1000/rs:.17g}"])
    else:d.append("Vsignal sigmA 0 0")
    if v>1.7:d.extend(["Vled ledtop 0 1.7","Rled cmp ledtop 1k","Eledsense ledmA 0 cmp ledtop 1"])
    else:d.append("Vledma ledmA 0 0")
    return d+[".op",".end"]
def measure():
    rows=[]
    for rail,rs,drive,drop,load in itertools.product((12.,15.),(2700.,3300.),("negative","zero","positive_minus_2","positive_rail"),(.3,.7),(None,10000.,100000.)):
        v={"negative":-rail,"zero":0.,"positive_minus_2":rail-2,"positive_rail":rail}[drive]
        w=ref(v,rs,drop,load);a=spice(deck(v,rs,drop,load),("out","sigmA","ledmA"));got=[a[0],a[1]/1000,a[2]/1000]
        e=max(abs(p-q)for p,q in zip(w,got))
        rows.append({"forced_rail_v":rail,"populated_output_series_ohm":rs,"source_population_matches_rail":rs==(2700 if rail==12 else 3300),
                     "forced_comparator_case":drive,"forced_comparator_v":v,"imposed_diode_drop_v":drop,"output_load_ohm":load,
                     "actual":got,"error":e,"numeric_pass":e<=LIMIT,"nominal_5V_exceeded":got[0]>5})
    return {"scope":"BMC070_original_output_series_supply_variants_forced_levels_and_conditional_diode_states",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit":LIMIT,
            "correct_population_cases":sum(q["source_population_matches_rail"]for q in rows),
            "correct_population_above_5v":sum(q["source_population_matches_rail"]and q["nominal_5V_exceeded"]for q in rows),
            "wrong_population_above_5v":sum(not q["source_population_matches_rail"]and q["nominal_5V_exceeded"]for q in rows),
            "actual_diode_IV_LED_and_TL074_drive_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
