"""All 128 imposed comparator output words and distinct original summing groups."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,A,LIMIT
from scripts.check_bmc059_visible_connectivity import GROUPS
SCENARIOS=((12.,47000.,-10.,10.,(10000.,22000.,47000.)),
           (15.,62000.,-12.,12.,(100000.,10000.,22000.)))
RIN={"3MX":200000.,"5MX":470000.,"8MX":750000.}
PROBES=("mix3","mix5","mix8","out3","out5","out8")
def reference(bits,scenario):
    rail,rf,low,high,loads=scenario
    vals=[high if b else low for b in bits];m=[]
    for name,members in GROUPS.items():
        r=RIN[name]
        m.append(-A*(rf/r)*sum(vals[j]for j in members)/(A+1+len(members)*rf/r))
    return m+[v*l/(l+1000)for v,l in zip(m,loads)]
def deck(bits,scenario):
    rail,rf,low,high,loads=scenario
    lines=["BMC059 forced comparator levels"]
    for j,b in enumerate(bits):lines.append(f"Vdrive{j} c{j} 0 {high if b else low}")
    for name,members,load,num in zip(GROUPS,GROUPS.values(),loads,(3,5,8)):
        for j in members:lines.append(f"Rin{num}_{j} c{j} sum{num} {RIN[name]}")
        lines += [f"Rf{num} mix{num} sum{num} {rf}",f"Gamp{num} 0 int{num} 0 sum{num} 1",
                  f"Ramp{num} int{num} 0 {A}",f"Ebuf{num} mix{num} 0 int{num} 0 1",
                  f"Rs{num} mix{num} out{num} 1k",f"Rl{num} out{num} 0 {load}"]
    return lines+[".op",".end"]
def measure():
    rows=[]
    for scenario,bits in itertools.product(SCENARIOS,itertools.product((0,1),repeat=7)):
        w=reference(bits,scenario);g=spice(deck(bits,scenario),PROBES);err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"bits_top_to_bottom":bits,"nominal_supply_v":scenario[0],"feedback_ohm":scenario[1],
                     "forced_low_high_v":scenario[2:4],"output_loads_ohm":scenario[4],
                     "expected_v":w,"actual_v":g,"max_error_v":err,"pass":err<=LIMIT})
    return {"scope":"BMC059_distinct_output_group_mixes_with_all_seven_comparator_levels_imposed",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "all_imposed_words_not_all_physically_reachable":True,
            "actual_comparator_saturation_and_output_drive_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
