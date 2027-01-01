"""Original simultaneous sum/difference block under imposed input and loads."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
A=100000.
LIMIT=1e-8
DRIVES=(-8.,-2.,0.,2.,8.)
LOADS=(10000.,100000.)
PROBES=("neg","pos","diff","oneg","opos","odiff")
def reference(a,b,l):
    n=-A*(a+b)/(A+3);p=-A*n/(A+2);d=A*(a-b)/(A+2);factor=l/(l+1000)
    return [n,p,d,n*factor,p*factor,d*factor]
def deck(a,b,l):
    lines=["BMC113 finite arithmetic block",f"Va a 0 {a}",f"Vb b 0 {b}",
        "Rna a nm 100k","Rnb b nm 100k","Rnf neg nm 100k",
        "Rpf neg pm 100k","Rpb pos pm 100k",
        "Rda a dp 100k","Rdg dp 0 100k","Rdb b dm 100k","Rdf diff dm 100k"]
    for out,plus,minus in (("neg","0","nm"),("pos","0","pm"),("diff","dp","dm")):
        lines.extend([f"G{out} 0 i{out} {plus} {minus} 1",f"R{out}gain i{out} 0 {A}",f"E{out} {out} 0 i{out} 0 1",
            f"R{out}ser {out} o{out} 1k",f"R{out}load o{out} 0 {l}"])
    return lines+[".op",".end"]
def measure():
    rows=[]
    for a,b,l in itertools.product(DRIVES,DRIVES,LOADS):
        g=spice(deck(a,b,l),PROBES);w=reference(a,b,l);err=max(abs(x-y)for x,y in zip(g,w))
        rows.append({"forced_a_v":a,"forced_b_v":b,"load_ohm_each":l,"actual_v":g,"expected_v":w,
            "error_v":err,"numeric_pass":err<=LIMIT,"necessary_12V_rail_refusal":max(abs(x)for x in g[:3])>=12})
    return {"scope":"BMC113_literal_simultaneous_three_arithmetic_outputs_finite_memoryless_amp",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,
        "necessary_12V_rail_refusals":sum(q["necessary_12V_rail_refusal"]for q in rows),
        "actual_TL074_input_output_current_and_swing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
