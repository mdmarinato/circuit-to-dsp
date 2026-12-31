"""Standard inverting amplifier remote-feedback load boundary (not full manufacturer circuit)."""
import argparse,itertools,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_cgs304_intake import measure as intake
from scripts import check_len_lfo_analog_threshold as worker

A=1e6
LOADS=(100.,330.,1000.,10000.,100000.)
VOLTAGES=(-5.,-2.5,0.,2.5,5.)
PROBES=("sum","amp","out")
LIMIT=1e-8

def deck(v,load,*,wrong=False):
    return ["Standard isolated remote-feedback inverter",f"Vdrive input 0 {v:.17g}",
            "Rinput input sum 100k","Rfeedback "+("amp" if wrong else "out")+" sum 100k",
            f"Eamp amp 0 0 sum {A:.17g}","Rseries amp out 330",f"Rload out 0 {load:.17g}",
            ".op",".end"]

def reference(v,load):
    ri=rf=100000.;rs=330.
    x,y=np.linalg.solve([[1/ri+1/rf,-1/rf],[A/rs-1/rf,1/rf+1/rs+1/load]],[v/ri,0.])
    return [float(x),float(-A*x),float(y)]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_cgs304_remote_feedback","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory):
    r=intake(directory)
    if r["manual_partial_topology"]["second_stage_feedback_pickoff"]!="after 330 ohm output series resistor":
        raise ValueError("Original stage feedback boundary differs")
    rows=[]
    for v,load in itertools.product(VOLTAGES,LOADS):
        want=reference(v,load);actual=run(deck(v,load))["values"]
        err=float(max(abs(np.asarray(actual)-want)))
        rows.append({"forced_input_V":v,"hypothetical_load_ohm":load,"actual_V":actual,"independent_finite_gain_V":want,
                     "max_error_V":err,"numeric_pass":err<=LIMIT,
                     "hypothetical_amplifier_output_current_A":(want[1]-want[2])/330,
                     "within_nominal_rail_voltage_only":abs(want[1])<12})
    wrong=run(deck(5,1000.,wrong=True))["values"]
    neg=float(max(abs(np.asarray(wrong)-reference(5,1000.))))
    if neg<=LIMIT:raise ValueError("Feedback sense-point mutation escaped")
    return {"scope":"generic_standard_inverting_remote_feedback_stage_conditional_DC_load_budget",
            "probes":PROBES,"hypothetical_finite_gain":A,"limit":LIMIT,"cases":len(rows),
            "numeric_passes":sum(r["numeric_pass"]for r in rows),
            "within_nominal_rail_voltage_only":sum(r["within_nominal_rail_voltage_only"]for r in rows),
            "rows":rows,"wrong_feedback_before_series_error_V":neg,
            "actual_current_limit_stability_and_TL072_qualified":False,
            "manufacturer_drawing_redistributed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory:print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact manufacturer assets")
