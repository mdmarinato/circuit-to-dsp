"""Original author saw-input holdout under both ceramic populations."""
import itertools
import json
import math
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import diode_probes
RATE=48000
R=100000.
TH=12/101
LIMIT=3e-5
def stimulus(rise):
    n=round(rise*RATE);x=np.zeros(n+3)
    x[:n+1]=np.linspace(0.,5.,n+1)
    return x
def measure():
    rows=[]
    for c,rise in itertools.product((1e-8,1e-7),(.01,.1,.5)):
        x=stimulus(rise);t=np.arange(len(x))/RATE;tau=R*c
        n=round(rise*RATE);w=5/rise*tau*(-np.expm1(-t[:n+1]/tau))
        d="\n".join([".netlist",f"Cedge in edge {c:.17g}","Rshunt edge 0 100k","Vp vp 0 DC 12","Rtop vp th 100k","Rbottom th 0 1k",".end",""])
        _,_,g=diode_probes(d,x,RATE,("edge","th"),sweep=False)
        a=g["edge"][:n+1];e=float(np.max(abs(a-w)));hits=np.flatnonzero(a>g["th"][:n+1])
        plateau=5/rise*tau;cross=None if plateau<=TH else -tau*math.log1p(-TH/plateau)
        if cross is not None and cross>rise:cross=None
        first=float(t[hits[0]])if len(hits) else None
        match=(first is None and cross is None)or(first is not None and cross is not None and abs(first-cross)<=1/RATE)
        rows.append({"source_cap_f":c,"rise_duration_s":rise,"ideal_ramp_peak_v":float(w[-1]),"actual_ramp_peak_v":float(a[-1]),
                     "first_above_threshold_sample_s":first,"ideal_crossing_s":cross,"max_error_v":e,
                     "numeric_pass":e<=LIMIT and match})
    return {"scope":"BMC071_author_saw_input_rising_segment_holdout_two_original_capacitor_populations",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit_v":LIMIT,"rate_hz":RATE,
            "actual_fitted_capacitor_comparator_delay_NOR_state_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
