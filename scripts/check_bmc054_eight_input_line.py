"""Author-described two-board alternate, ideal shared busses and single output pair."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_mix import deck,PROFILES,LOADS,reference as stock_ref,level_ref,spice,A,LIMIT
PAIRS=((PROFILES[0],PROFILES[1]),(PROFILES[2],PROFILES[3]),(PROFILES[4],PROFILES[0]))
DRIVES=(((0.,0.,0.,0.),(0.,0.,0.,0.)),((1.,-2.,.75,3.),(0.,0.,0.,0.)),
        ((0.,0.,0.,0.),(1.,2.,-1.,-.5)),((-.7,1.,-2.,.25),(1.,-.5,2.,-1.)))
PROBES=tuple(f"channel{i}"for i in range(1,5))+tuple(f"Bchannel{i}"for i in range(1,5))+("LBUSS","RBUSS","mixL","mixR","LO","RO")
def reference(pair,drive,loads):
    channels=[];pans=[]
    for (levels,source,p),d in zip(pair,drive):
        channels.extend(level_ref(f,r,v)[2]for f,r,v in zip(levels,source,d));pans.extend(p)
    buses=[];outs=[]
    for side in range(2):
        rs=[100000*(1+p[side]*(1-p[side]))for p in pans]
        bus=sum(ch*p[side]/r for ch,p,r in zip(channels,pans,rs))/(sum(1/r for r in rs)+(A+1)/100000)
        buses.append(bus);outs.append(-A*bus)
    return [*channels,*buses,*outs,*[v*l/(1000+l)for v,l in zip(outs,loads)]]
def alternate(pair,drive,loads,wrong=False):
    a=deck(pair[0],drive[0],loads);b=deck(pair[1],drive[1],loads)
    second=[]
    def node(n):return n if n in ("0","LBUSS","RBUSS")else "B"+n
    for line in b[1:-2]:
        t=line.split()
        if t[0]=="RfbL":break
        # Four-input level/pan cells only. Rename all components and all private
        # nodes, retaining just the two author-described shared bus names.
        n=t[0];count=4 if n.startswith(("G","E"))else 2
        second.append(" ".join([n[0]+"B"+n[1:],*[node(x)for x in t[1:1+count]],*t[1+count:]]))
    if sum(q.startswith("RBmix")for q in second)!=8:raise ValueError("Second board pan routes missing")
    if wrong:second=[x.replace(" RBUSS "," LBUSS ")for x in second]
    return [a[0],*a[1:-2],*second,".op",".end"]
def measure():
    rows=[]
    for pair,drive,loads in itertools.product(PAIRS,DRIVES,LOADS):
        want=reference(pair,drive,loads);got=spice(alternate(pair,drive,loads),PROBES)
        err=max(abs(x-y)for x,y in zip(got,want))
        rows.append({"board_profiles":pair,"board_drives_v":drive,"line_load_ohm":loads,"expected":want,"actual":got,
                     "max_error_v":err,"pass":err<=LIMIT})
    pair=PAIRS[0];drive=DRIVES[2];loads=LOADS[0]
    wrong=spice(alternate(pair,drive,loads,True),PROBES)
    err=max(abs(x-y)for x,y in zip(wrong,reference(pair,drive,loads)))
    return {"scope":"BMC054_author_described_eight_input_alternate_shared_busses_finite_ideal_line_only",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"observation_count":len(rows)*len(PROBES),"limit_v":LIMIT,
            "wrong_second_right_bus_error_v":err,"stock_four_input_reference_distinct":True,
            "second_board_output_amp_population_omitted_in_conditional_alternate":True,
            "actual_two_board_power_ground_and_copper_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
