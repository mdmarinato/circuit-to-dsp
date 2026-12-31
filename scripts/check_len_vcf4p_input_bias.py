"""Original VCF4P coupling-capacitor input follower DC bias diagnostic.

The source has no explicit DC return after C7. A separate authored resistor
control tests the missing-return mechanism, never modifying the original.
"""
import argparse,json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as dc_worker
PROBES=("plus","buf","divider","first","qinput")
INPUTS=(-1.,0.,1.)
LIMIT=.01


def deck(model,voltage,diagnostic=False):
    rows=["Forced isolated original input follower DC",f"Vin vin 0 {voltage}","R1 vin 0 100k",
          "C7 vin plus 10u","Vplus vp 0 12","Vminus vn 0 -12","Xinput plus buf vp vn buf TL074",
          "R2 buf divider 36k","R3 divider qinput 24k","R4 qinput 0 1k","R5 divider first 10k",
          "R6 first 0 200","R7 first cellout 10k","Vcellout cellout 0 0"]
    if diagnostic:rows.append("Rdiagnostic plus 0 1Meg")
    return rows+model.strip().splitlines()+[".op",".end"]


def run(lines):
    try:
        q=subprocess.run([sys.executable,"-m","scripts.check_len_vcf4p_input_bias","--worker"],
            input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=15)
        return {"status":"observed",**json.loads(q.stdout)}
    except subprocess.TimeoutExpired:return {"status":"refused","reason":"isolated OP timeout"}
    except subprocess.CalledProcessError:return {"status":"refused","reason":"isolated OP failed"}


def measure(directory,model_path):
    topology(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    for value in INPUTS:
        for diag in (False,True):
            r=run(deck(model,value,diag))
            safe=r["status"]=="observed" and abs(r["values"][1])<=LIMIT
            rows.append({"input_DC_V":value,"authored_non_source_return_present":diag,"observation":r,
                         "centered_DC_test_pass":safe})
    originals=[v for v in rows if not v["authored_non_source_return_present"]]
    diagnostics=[v for v in rows if v["authored_non_source_return_present"]]
    return {"scope":"actual_translated_TL074_original_VCF4P_input_bias_missing_return_diagnostic",
            "model_sha256":TL074_SHA,"forced_first_cell_output_v":0,"Q_VCA_input_loading_included":False,
            "original_C7_after_R1":True,"original_explicit_DC_return_after_C7_present":False,
            "authored_diagnostic_return_ohm":1000000,"diagnostic_is_original_source_component":False,
            "centered_DC_limit_v":LIMIT,"rows":rows,"original_centered_passes":sum(v["centered_DC_test_pass"] for v in originals),
            "diagnostic_centered_passes":sum(v["centered_DC_test_pass"] for v in diagnostics),
            "actual_original_input_buffer_qualified":False,"hardware_fault_proven":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact source and TL074 macro")
