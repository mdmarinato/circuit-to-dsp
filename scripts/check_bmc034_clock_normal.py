"""Version-specific clock normal under explicit jack states and imposed sources."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice,LIMIT
from scripts.check_super_vcas_slider_cv import segment
REVISIONS={"version1":0.,"version1_1":47000.}
STATES=("normal","external","open")
DRIVES=((-6.,2.),(0.,0.),(6.,-3.))
EXT_R=(0.,1000.,10000.)
PROBES=("CS","CT","i(vint)","i(vext)")
def reference(rev,state,drive,ext_r):
    series=REVISIONS[rev];vint,vext=drive
    if state=="normal":
        ct=vint*100000/(100000+series)
        return [ct,ct,-ct/100000,0.]
    if state=="external":
        ct=vext*100000/(100000+ext_r)
        return [vint,ct,0.,-ct/100000]
    return [vint,0.,0.,0.]
def deck(rev,state,drive,ext_r):
    vint,vext=drive
    lines=["BMC034 forced clock port fixture",f"Vint internal 0 {vint}",f"Vext external 0 {vext}",
           segment("clock_series","internal","CS",REVISIONS[rev]),"Rreturn CT 0 100k"]
    if state=="normal":lines.append("Vnormal CS CT 0")
    elif state=="external":lines.append(segment("external_series","external","CT",ext_r))
    return lines+[".op",".end"]
def measure():
    rows=[]
    for rev,state,drive,ext_r in itertools.product(REVISIONS,STATES,DRIVES,EXT_R):
        w=reference(rev,state,drive,ext_r);g=spice(deck(rev,state,drive,ext_r),PROBES)
        err=max(abs(a-b)for a,b in zip(w,g))
        rows.append({"revision":rev,"imposed_clock_jack_state":state,"forced_internal_external_v":drive,"imposed_external_source_ohm":ext_r,
                     "expected_v_and_a":w,"actual_v_and_a":g,"max_error_v_or_a":err,"pass":err<=LIMIT})
    return {"scope":"BMC034_distinct_clock_normal_paths_with_imposed_contact_states_and_unloaded_comparator",
            "rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v_or_a":LIMIT,
            "normal_transfer_revision1_1":100000/147000,"actual_jack_physical_pin_assignment_and_switching_transient_qualified":False,
            "actual_LF347_oscillator_comparator_input_and_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
