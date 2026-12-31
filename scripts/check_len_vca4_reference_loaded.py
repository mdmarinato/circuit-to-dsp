"""Exact known fixed-25 C LM4040 macro diagnostic under original VCA CV load.

Original vendor execution and historical low corner refusal are not
overridden. The source's 1 kΩ feed and all four pot/divider loads are
retained; no SSI2164 control-port current or actual installed hardware.
"""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_cv_amplifiers import deck as control_deck
from scripts.check_len_vca4_cv_panel import MASKS,SETTINGS
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_attenuverter_reference import vendor_assets,MODEL_SHA
from scripts.check_len_attenuverter_reference_fixed_temp import normalize
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_attenuverter_reference as dc_worker
PROBES=("ref","i(vfeed)","i(vshunt)")+tuple(f"i(vrefdraw{i})" for i in range(1,5))+tuple(f"control{i}" for i in range(1,5))
LIMIT_A=1e-9

def deck(refmodel,controlmodel,mask,levels,cvs,tol):
    rows=control_deck(controlmodel,mask,levels,cvs,1000.)[:-2]
    rows=[r for r in rows if not r.startswith("Vref ")]
    for i in range(1,5):
        for j,r in enumerate(rows):
            if r.startswith((f"Rlevel{i}b ",f"Vlevel{i}b ",f"Rplus{i} ")):
                if " ref " not in r:raise ValueError("Original level or divider reference seam differs.")
                rows[j]=r.replace(" ref ",f" ref{i} ")
        rows.append(f"Vrefdraw{i} ref ref{i} 0")
    rows+=["Vfeed vp feed 0","R1 feed ref 1k","Vshunt ref cathode 0",f"Xref cathode 0 LM4040_NB5P0 PARAMS: TOL={tol}"]
    return rows+refmodel.strip().splitlines()+[".temp 25",".op",".end"]

def run(lines):
    try:
        r=subprocess.run([sys.executable,"-m","scripts.check_len_vca4_reference_loaded","--worker"],
            input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=8)
        return json.loads(r.stdout)
    except subprocess.TimeoutExpired:return {"status":"refused","reason":"isolated operating point timeout"}
    except subprocess.SubprocessError:return {"status":"refused","reason":"isolated worker failure"}

def measure(directory,tl074,pdf,archive):
    topology(directory);model=vendor_assets(pdf,archive);control=translate_linear_poly(model_bytes(tl074,TL074_SHA))
    native=run(deck(model,control,MASKS[0],*SETTINGS[0],0));rows=[]
    for mask,(levels,cvs),tol in itertools.product((MASKS[0],MASKS[-1]),SETTINGS,(-1,0,1)):
        r=run(deck(normalize(model,tol),control,mask,levels,cvs,tol))
        row={"patched":mask,"level_fixed_fractions":levels,"cv_fixed_fractions":cvs,"model_TOL":tol,
             "observation":r,"prior_initial_corner_consistent":tol!=-1,"diagnostic_consistent":False}
        if r["status"]=="observed":
            v=r["values"];feed=v["i(vfeed)"];shunt=v["i(vshunt)"];load=sum(v[f"i(vrefdraw{i})"] for i in range(1,5))
            kcl=max(abs(feed-shunt-load),abs(feed-(12-v["ref"])/1000))
            row.update(reference_v=v["ref"],feed_A=feed,shunt_A=shunt,load_A=load,max_KCL_error_A=kcl,
                diagnostic_consistent=bool(kcl<=LIMIT_A and 74e-6<=shunt<=.015 and abs(v["ref"]-5)<=.019 and tol!=-1))
        rows.append(row)
    return {"scope":"fixed_25C_normalized_LM4040_loaded_original_quad_VCA_CV_chain_diagnostic_only",
        "model_member_sha256":MODEL_SHA,"control_model_sha256":TL074_SHA,"series_feed_ohm":1000,"temperature_c":25,
        "native_attempt":native,"results":rows,"KCL_limit_A":LIMIT_A,"chip_control_port_loading_included":False,
        "original_vendor_model_qualified":False,"actual_reference_in_circuit_qualified":False,"actual_SSI2164_gain_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--pdf",type=Path);p.add_argument("--archive",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin),False),allow_nan=False))
    elif all((a.directory,a.tl074,a.pdf,a.archive)):
        print(json.dumps(measure(a.directory,a.tl074,a.pdf,a.archive),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and models.")
