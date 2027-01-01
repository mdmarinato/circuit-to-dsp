"""Isolated original visible 220 pF integrator DC anchoring diagnostic."""
import argparse,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_svfs_visual_boundary import measure as visual
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
PROBES=("summing","amp")
CURRENTS=(-100e-9,0.,100e-9)
BOUND=8.
LIMIT=.01

def deck(model,current,diagnostic_return=False):
    rows=["Isolated original visible 220p integrator",f"Iforced 0 summing {current:.17g}","Cfeedback amp summing 220p",
          "Vplus vp 0 12","Vminus vn 0 -12","Xamp 0 summing vp vn amp TL074","Rload amp 0 100k"]
    if diagnostic_return:rows.append("Rhypothetical amp summing 1meg")
    return [*rows,*model.strip().splitlines(),".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_svfs_integrator_bias","--worker"],input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,timeout=30)
    if p.returncode:return {"status":"solver_refused","stderr":p.stderr[-500:]}
    return {"status":"observed",**json.loads(p.stdout)}

def measure(directory,tl074):
    t=visual(directory)
    if t["visible_topology_values"]["integrator_feedback_cap_F"]!=220e-12:raise ValueError("Original visual feedback capacitance differs")
    model=translate_linear_poly(model_bytes(tl074,TL074_SHA));rows=[]
    for actual_return in (False,True):
        for current in CURRENTS:
            result=run(deck(model,current,actual_return))
            row={"forced_output_current_A":current,"hypothetical_return_added":actual_return,**result}
            if result["status"]=="observed":
                values=result["values"];row["observed_within_linear_bound"]=abs(values[1])<=BOUND
                # Original isolated cap has no finite independent DC gain target.
                row["independent_DC_target_V"]=[0.,-current*1e6]if actual_return else None
                row["independent_error_V"]=float(max(abs(np.asarray(values)-row["independent_DC_target_V"])))if actual_return else None
                row["qualified_conditional_DC"]=actual_return and row["observed_within_linear_bound"]and row["independent_error_V"]<=LIMIT
            else:row["qualified_conditional_DC"]=False;row["independent_DC_target_V"]=None
            rows.append(row)
    return {"scope":"isolated_visible_SVFs_220p_integrator_DC_diagnostic_not_whole_loop","model_sha256":TL074_SHA,
            "probes":PROBES,"linear_interval_abs_V":BOUND,"hypothetical_return_limit_V":LIMIT,"rows":rows,
            "original_isolated_capacitor_has_no_DC_feedback_resistor":True,"actual_complete_filter_feedback_could_supply_DC_return":True,
            "hypothetical_return_not_original":True,"actual_DSP_or_TL074PW_grade_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original directory and model")
