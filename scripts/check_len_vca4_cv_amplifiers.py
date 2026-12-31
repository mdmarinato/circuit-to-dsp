"""Actual translated TL074 CV amplifiers with original level/CV network.

The LM4040 is replaced only by an explicit ideal 5 V source. The SSI2164
control input is unloaded: nominal manufacturer slope is a conditional
algebraic diagnostic, not measured gain or a chip model.
"""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_cv_panel import MASKS,SETTINGS,SOURCES,VBIAS,deck as passive_deck,reference as panel_ref
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as dc_worker
PROBES=tuple(f"control{i}" for i in range(1,5))
LIMIT=.02

def deck(model,mask,levels,cvs,source):
    rows=passive_deck(mask,levels,cvs,source)[:-2]
    rows=[r for r in rows if not r.startswith("Vbias ")]
    for ch in range(1,5):
        for j,r in enumerate(rows):
            if r.startswith((f"Rloadlevel{ch} ",f"Rloadcv{ch} ")):
                rows[j]=r.replace(" bias ",f" minus{ch} ")
        rows.extend((f"Rplus{ch} ref plus{ch} 25.5k",f"Rground{ch} plus{ch} 0 11k",
                     f"Rfeedback{ch} control{ch} minus{ch} 60.1k",
                     f"Xcontrol{ch} plus{ch} minus{ch} vp vn control{ch} TL074"))
    rows.extend(("Vplus vp 0 12","Vminus vn 0 -12"))
    return rows+model.strip().splitlines()+[".op",".end"]

def reference(mask,levels,cvs,source):
    vals=panel_ref(mask,levels,cvs,source)
    return [VBIAS+60100*((VBIAS-vals[4+j])/75000+(VBIAS-vals[8+j])/150000) for j in range(4)]

def run(lines):
    r=subprocess.run([sys.executable,"-m","scripts.check_len_vca4_cv_amplifiers","--worker"],input=json.dumps(lines),
        text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(r.stdout)

def measure(directory,model_path):
    topology(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    for mask,(levels,cvs),source in itertools.product(MASKS,SETTINGS,SOURCES):
        want=reference(mask,levels,cvs,source);actual=run(deck(model,mask,levels,cvs,source))["values"]
        errors=abs(np.asarray(actual)-want);gain=[-v/.033 for v in actual]
        rows.append({"patched":mask,"level_fixed_fractions":levels,"cv_fixed_fractions":cvs,"source_ohm":source,
                      "actual_control_v":actual,"ideal_control_v":want,"max_error_v":float(max(errors)),
                      "conditional_nominal_gain_db":gain,"outside_manufacturer_nominal_range":[not -100<=g<=20 for g in gain],
                      "pass_cv_only":bool(np.all(errors<=LIMIT))})
    return {"scope":"actual_isolated_translated_TL074_quad_VCA_control_voltage_only","model_sha256":TL074_SHA,
            "forced_reference_v":5.,"chip_control_input_loading_included":False,"rows":rows,
            "control_observations":len(rows)*4,"limit_v":LIMIT,"actual_LM4040_qualified":False,
            "nominal_gain_slope_is_algebra_only":True,"actual_SSI2164_gain_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and TL074 macro.")
