"""Conditional BMC101 LED and gate divider under imposed branch voltages."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
DRIVES=(-12.,0.,5.,9.,11.,14.)
DROPS=((.6,1.6),(.8,2.2))
LOADS=(None,10000.,100000.)
LIMIT=1e-7

def reference(v,gate_drop,led_drop,load):
    if v<=0:return [0.,0.,0.]
    lower=2200 if load is None else 2200*load/(2200+load)
    vg=(v-gate_drop)*lower/(2700+lower)
    return [vg,(v-gate_drop)/(2700+lower),(v-led_drop)/10000]

def deck(v,gate_drop,led_drop,load):
    lines=["BMC101 imposed comparator and diode states",f"Vcmp gate_internal 0 {v}","Rlower gt 0 2.2k"]
    if v<=0:
        lines += ["Vgatecurrent probe_gate 0 0","Vledcurrent probe_led 0 0",
                  "Rgate_probe probe_gate 0 1G","Rled_probe probe_led 0 1G"]
    else:
        lines += [f"Vgd gate_internal rectified {gate_drop}","Rupper rectified gt 2.7k",
                  "Rled gate_internal led_anode 10k",f"Vld led_anode 0 {led_drop}",
                  "Egate probe_gate 0 rectified gt 0.00037037037037037035",
                  "Eled probe_led 0 gate_internal led_anode 0.0001"]
    if load is not None:lines.append(f"Rload gt 0 {load}")
    return lines+[".op",".end"]

def spice(v,gate_drop,led_drop,load):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES=('gt','probe_gate','probe_led');print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(deck(v,gate_drop,led_drop,load)),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure(directory):
    d=pinned(directory);rows=[]
    for v,(gd,ld),load in itertools.product(DRIVES,DROPS,LOADS):
        want=reference(v,gd,ld,load);got=spice(v,gd,ld,load);err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"forced_comparator_output_v":v,"forced_gate_drop_v":gd if v>0 else None,
                     "forced_led_drop_v":ld if v>0 else None,"imposed_load_ohm":load,
                     "expected_gate_v_gate_a_led_a":want,"actual_gate_v_gate_a_led_a":got,"max_error_numeric":err,"pass":err<=LIMIT})
    return {"scope":"BMC101_gate_divider_and_LED_loaded_current_budget_forced_comparator_output_and_diode_states",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"passes":sum(r["pass"]for r in rows),
            "limit_v_or_a":LIMIT,"above_5v_output_count":sum(r["actual_gate_v_gate_a_led_a"][0]>5 for r in rows),
            "actual_comparator_output_swing_diode_or_LED_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
