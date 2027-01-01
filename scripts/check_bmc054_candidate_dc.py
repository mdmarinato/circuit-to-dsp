"""Stock line path candidate DC under forced rails; preserve rail and numeric refusals."""
import argparse
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_candidate import candidate,model_bytes,translate_linear_poly,TL074_SHA,RAILS
from scripts.check_bmc054_line_mix import reference,PROFILES,LOADS,PROBES,spice
DRIVES=((0.,0.,0.,0.),(1.,-2.,.75,3.),(-5.,5.,-2.,1.),(6.,6.,6.,6.),(8.,8.,-8.,-8.))
LIMIT=.01
def dc_deck(profile,drive,loads,rail,model):
    lines=candidate(profile,drive,loads,rail,model).splitlines()
    out=[]
    for l in lines:
        a=l.split()
        if a and a[0].startswith("Vdrive"):
            v=drive[int(a[0].removeprefix("Vdrive"))-1]
            out.append(" ".join(a[:3]+[str(v)]))
        elif l and l not in (".netlist",".end"):out.append(l)
    return ["BMC054 translated candidate DC",*out,".op",".end"]
def measure(tl074):
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for profile,drive,loads,rail in itertools.product(PROFILES,DRIVES,LOADS[:2],RAILS):
        want=reference(profile,drive,loads)
        peak=max(abs(want[k])for k in (0,1,2,3,6,7))
        row={"profile":profile,"input_v":drive,"load_ohm":loads,"forced_rail_v":rail,"ideal_expected":want,"ideal_stage_peak_v":peak}
        if peak>=rail:row.update(status="necessary_rail_refusal")
        else:
            got=spice(dc_deck(profile,drive,loads,rail,model),PROBES);err=max(abs(a-b)for a,b in zip(got,want))
            row.update(status="conditional_candidate_numeric",actual=got,max_error_v=err,numeric_pass=err<=LIMIT)
        rows.append(row)
    tested=[r for r in rows if "numeric_pass"in r]
    return {"scope":"BMC054_stock_line_translated_TL074_candidate_forced_DC_no_headphone_load",
            "candidate_model_sha256":TL074_SHA,"rows":rows,"tested":len(tested),"passes":sum(r["numeric_pass"]for r in tested),
            "rail_refusals":len(rows)-len(tested),"limit_v":LIMIT,"native_POLY_engine_qualified":False,
            "actual_package_headroom_board_or_headphone_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tl074",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
