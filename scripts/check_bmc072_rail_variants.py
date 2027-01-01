"""Source positive-supply filter and isolated regulator-output bypass populations."""
import itertools
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
FREQS=(20,100,1000,5000,20000,100000,1000000)
LIMIT=1e-10
def ref(hz,series,cap,load):
    return 1/(1+series*((0 if load is None else 1/load)+2j*math.pi*hz*cap))
def deck(c,rs,load,drive):
    d=[".netlist",f"Vinput ext 0 DC 12 AC {int(drive==0)}",f"Vreg regsrc 0 DC 5 AC {int(drive==1)}",
       "Rinput ext vp 10","Cin vp 0 10u",f"Rout regsrc v5 {rs}","Cbulk v5 0 10u",
       f"Ccmp v5 0 {c:.17g}",f"Clogic v5 0 {c:.17g}"]
    if load is not None:d.extend([f"Rinload vp 0 {load}",f"Routload v5 0 {load}"])
    return "\n".join(d+[".end",""])
def measure():
    cases=list(itertools.product((1e-8,1e-7),(.1,1.,10.),(None,1000.,10000.),(0,1)))
    values=ac_responses({str(i):deck(*p)for i,p in enumerate(cases)},FREQS,probes=("vp","v5"))
    rows=[]
    for i,(c,rs,load,drive)in enumerate(cases):
        for hz,a in zip(FREQS,values[str(i)]):
            want=ref(hz,10 if drive==0 else rs,1e-5 if drive==0 else 1e-5+2*c,load)
            e=max(abs(a[drive]-want),abs(a[1-drive]))
            rows.append({"source_ceramic_f_each":c,"imposed_regulator_out_series_ohm":rs,"imposed_load_ohm":load,"driven_port":drive,
                         "hz":hz,"actual":[a[drive].real,a[drive].imag],"isolated_other_port_abs":abs(a[1-drive]),"error":e,"numeric_pass":e<=LIMIT})
    return {"scope":"BMC072_original_input_RC_and_two_regulator_output_bypass_populations_separate_forced_ports",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit":LIMIT,
            "output_cap_totals_f":{"drawn":1e-5+2e-8,"BOM":1e-5+2e-7},
            "actual_regulator_psrr_output_impedance_supply_current_and_cap_ESR_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
