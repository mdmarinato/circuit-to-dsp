"""Measure translated TL074 rail demand against official diode graph coverage.

Exact 10 uF/100 nF nominal rail capacitors included in the DC bench. Rails
are explicit ideal +/-12 or diagnostic +/-15 V: no MBR150 replacement or
rail voltage drop inferred from the typical graph or low-current estimate.
"""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_ideal import signal_rows,source_review,audit,STATES,SOURCE_OHMS
from scripts.check_len_bus_driver_vendor import model_bytes,TL074_SHA,translate_linear_poly
from scripts.check_len_attenuverter_reference import worker as op_worker

STIMULI=((0.,0.),(-5.,0.),(5.,5.),(-1.,5.))
PROBES=("incv","ingate","cvfront","cvbusbuffer","gatefront","gatebusbuffer","buscv","busgate","vp#branch","vn#branch")
MIN_GRAPH_A=.02
MAX_GRAPH_A=3.
TI_PDF_SHA="e884f5ddb351d5652c811182d05e696dc57f101c3c7a40b63f23d072e3b9136a"
TI_PDF_URL="https://www.ti.com/lit/ds/symlink/tl074.pdf"
TYP_IQ_A=.0014
MAX_IQ_A=.0025


def deck(model,mask,closed,rs,rail,stim):
    if tuple(stim) not in STIMULI:raise ValueError("Unreviewed DC bench stimulus.")
    rows=signal_rows(mask,closed,0,rs,model=True,rail=rail)
    for i,v in enumerate(rows):
        if v.startswith("Vinput"):
            driver=int(v.split()[0][-1]);rows[i]=v.split(" AC ")[0]+f" DC {stim[driver]:.17g}"
    # All four exact nominal source capacitors, no fitted ESR/leakage.
    rows.extend(("C1 vplus 0 10u","C2 0 vminus 10u","C3 vplus 0 100n","C4 0 vminus 100n"))
    return ["Bus Driver translated macro ideal-rail DC",*rows[1:],*model.strip().splitlines(),".op",".end"]


def observe(lines,count=0):
    try:
        q=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker"],cwd=ROOT,input=json.dumps({"lines":lines,"control_count":count}),text=True,
                         capture_output=True,check=True,timeout=10)
        return json.loads(q.stdout)
    except subprocess.TimeoutExpired:return {"status":"refused","reason":"isolated DC timeout"}
    except (subprocess.SubprocessError,ValueError):return {"status":"refused","reason":"isolated DC worker failed"}


def quiescent_control(model,count):
    if count not in (1,4):raise ValueError("Require single or four explicit independent macro instances.")
    rows=["Translated TL074 no external load follower control","VP vplus 0 15","VN vminus 0 -15"]
    rows.extend(f"XU{i} 0 out{i} vplus vminus out{i} TL074" for i in range(1,count+1))
    return [*rows,*model.strip().splitlines(),".temp 25",".op",".end"]


def measure(directory,model_path,pdf):
    if sha256(Path(pdf).read_bytes()).hexdigest()!=TI_PDF_SHA:raise ValueError("Require exact TL074 datasheet.")
    audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    for rail,mask,closed,rs,stim in itertools.product((12,15),STATES,(False,True),SOURCE_OHMS,STIMULI):
        r=observe(deck(model,mask,closed,rs,rail,stim))
        row={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs,"external_DC_v":stim,"observation":r}
        if r["status"]=="observed":
            v=r["values"]
            currents=(-v["vp#branch"],v["vn#branch"])
            row.update(positive_rail_demand_a=currents[0],negative_rail_demand_a=currents[1],
                       positive_within_graph=MIN_GRAPH_A<=currents[0]<=MAX_GRAPH_A,
                       negative_within_graph=MIN_GRAPH_A<=currents[1]<=MAX_GRAPH_A,
                       diode_drop_v=None)
        rows.append(row)
    controls=[]
    for count in (1,4):
        r=observe(quiescent_control(model,count),count)
        item={"independent_macro_instances":count,"rail_v":15,"temperature_c":25,"observation":r,
              "datasheet_max_per_amplifier_a":MAX_IQ_A}
        if r["status"]=="observed":
            v=r["values"];pos=-v["vp#branch"]/count;neg=v["vn#branch"]/count
            item.update(positive_current_per_instance_a=pos,negative_current_per_instance_a=neg,
                        max_abs_output_v=max(abs(v[f"out{i}"]) for i in range(1,count+1)),
                        within_no_load_datasheet_current_screen=0<=pos<=MAX_IQ_A and 0<=neg<=MAX_IQ_A)
        controls.append(item)
    return {"scope":"translated_TL074_ideal_rail_DC_current_demand_only","stimuli":STIMULI,"source_ohm":SOURCE_OHMS,
            "original_nominal_capacitors_f":[10e-6,10e-6,100e-9,100e-9],"graph_current_range_a":[MIN_GRAPH_A,MAX_GRAPH_A],
            "cases":len(rows),"observed":sum(v["observation"]["status"]=="observed" for v in rows),
            "results":rows,"TL074_datasheet_url":TI_PDF_URL,"TL074_datasheet_sha256":TI_PDF_SHA,
            "TL074_quiescent_table_typ_a":TYP_IQ_A,"TL074_quiescent_table_max_a":MAX_IQ_A,
            "quiescent_control":controls,"quiescent_control_scope":"25 C +/−15 V unloaded unity follower, near-zero output; not exact open-loop manufacturer test",
            "diode_drop_inferred":False,"actual_vendor_model_qualified":False,"actual_power_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path)
    p.add_argument("--pdf",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        import scripts.check_len_attenuverter_reference as common
        request=json.load(sys.stdin);count=request["control_count"]
        if count not in (0,1,4):raise ValueError("Invalid probe population.")
        common.PROBES=PROBES if count==0 else tuple(f"out{i}" for i in range(1,count+1))+("vp#branch","vn#branch")
        print(json.dumps(op_worker(request["lines"],False),allow_nan=False))
    elif a.directory and a.tl074 and a.pdf:print(json.dumps(measure(a.directory,a.tl074,a.pdf),separators=(",",":"),allow_nan=False))
    else:p.error("Require original source and vendor model paths.")
