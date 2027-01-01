"""Forced output boundaries, not a prediction of TL074 or diode behavior."""
import itertools
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_level_dc import spice
LIMIT=1e-8
def ref(v,drop,led,load):
    r=2200. if load is None else 1/(1/2200+1/load)
    out=max(0.,v-drop)*r/(2700+r)
    return [out,max(0.,v-drop)/(2700+r),max(0.,v-led)/1000]
def deck(v,drop,led,load):
    d=["BMC069 forced comparator and conditional fixed diode drops",f"Vcmp cmp 0 {v}","Rbottom out 0 2.2k"]
    if load is not None:d.append(f"Rload out 0 {load}")
    if v>drop:d.extend([f"Vdrop cmp anode {drop}","Rseries anode out 2.7k","Eisense signal_ma 0 anode out 0.37037037037037037"])
    else:d.append("Vsignal_ma signal_ma 0 0")
    if v>led:d.extend([f"Vled ledtop 0 {led}","Rled cmp ledtop 1k","Eledsense led_ma 0 cmp ledtop 1"])
    else:d.append("Vled_ma led_ma 0 0")
    return d+[".op",".end"]
def measure():
    rows=[]
    for v,d,l,rl in itertools.product((-12.,-10.,0.,.7,5.,10.,11.,12.),(.3,.7,1.),(1.7,2.2),(None,10000.,100000.)):
        expected=ref(v,d,l,rl)
        got=spice(deck(v,d,l,rl),("out","signal_ma","led_ma"))
        actual=[got[0],got[1]/1000,got[2]/1000]
        error=max(abs(a-b)for a,b in zip(actual,expected))
        rows.append({"forced_comparator_v":v,"imposed_signal_drop_v":d,"imposed_LED_drop_v":l,"imposed_load_ohm":rl,"actual":actual,"expected":expected,"error":error,"numeric_pass":error<=LIMIT,"above_nominal_5v":actual[0]>5})
    return {"scope":"BMC069_four_identical_visible_output_topologies_forced_comparator_and_fixed_diode_states","rows":rows,"passes":sum(r["numeric_pass"]for r in rows),"limit":LIMIT,"above_nominal_5v":sum(r["above_nominal_5v"]for r in rows),"actual_diode_IV_TL074_swing_loaded_current_LED_light_AND_pulse_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
