"""Original LM339 pullup under forced collector and CMOS receiver current boundaries."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
RAILS=(4.75,5.,5.25)
RECEIVERS=(-1e-6,0.,1e-6)
def ref(vdd,mode,forced,receiver):
    if mode=="released":
        total=forced+receiver
        return [vdd-10000*total,total,forced]
    pull=(vdd-forced)/10000
    return [forced,pull,pull-receiver]
def deck(vdd,mode,forced,receiver):
    d=["BMC072 original 10k comparator pullup",f"Vdd vdd 0 {vdd}","Rpull vdd logic 10k",f"Ireceiver logic 0 {receiver}"]
    if mode=="released":d.append(f"Icollector logic 0 {forced}")
    else:d.append(f"Vcollector logic 0 {forced}")
    return d+[".op",".end"]
def measure():
    rows=[]
    for vdd,mode,receiver in itertools.product(RAILS,("released","forced_low"),RECEIVERS):
        for f in ((0.,50e-9,1e-6)if mode=="released"else(0.,.15,.4,.7)):
            a=spice(deck(vdd,mode,f,receiver),("logic",))[0]
            pull=(vdd-a)/10000
            actual=[a,pull,pull-receiver]
            w=ref(vdd,mode,f,receiver)
            err=max(abs(p-q)for p,q in zip(actual,w))
            # Only the separate CD4001B candidate table at 5 V is checked.
            if vdd!=5:state=None
            elif a<=1.5:state="low_candidate"
            elif a>=3.5:state="high_candidate"
            else:state="indeterminate_candidate"
            rows.append({"forced_vdd_v":vdd,"collector_mode":mode,"imposed_collector_A_or_V":f,"imposed_receiver_a":receiver,
                         "actual":actual,"expected":w,"max_error":err,"numeric_pass":err<=LIMIT,
                         "candidate_4001B_5v_state":state,"logic_above_vdd":a>vdd,"logic_below_ground":a<0})
    return {"scope":"BMC072_original_open_collector_10k_pullup_under_forced_current_and_voltage_boundaries",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit":LIMIT,
            "nominal_5v_candidate_state_cases":sum(q["candidate_4001B_5v_state"]is not None for q in rows),
            "table_state_unknown_cases":sum(q["candidate_4001B_5v_state"]is None for q in rows),
            "above_vdd_cases":sum(q["logic_above_vdd"]for q in rows),
            "actual_LM339_saturation_leakage_other_logic_populations_and_protection_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
