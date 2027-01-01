"""Generic isolated remote-feedback stage and pinned TI TL072 family, conditional loads."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_cgs304_intake import pinned
from scripts.check_cgs304_remote_feedback import LOADS,VOLTAGES,PROBES,reference
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
from scripts.spice_decks import ac_responses

FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
DC_LIMIT=.01
DB_LIMIT=.1
PHASE_LIMIT=2.
PREVIOUS_SHA="ca5d7f2547ffa8f9d825b37f61124cc70e82cb5ea18618908bd907264d8fd10e"

def body(model,load,*,wrong=False):
    return ["Rinput input sum 100k","Rfeedback "+("amp"if wrong else "out")+" sum 100k",
            "Vplus vp 0 12","Vminus vn 0 -12","Xamp 0 sum vp vn amp TL072",
            "Rseries amp out 330",f"Rload out 0 {load:.17g}",*model.strip().splitlines()]

def ac_deck(model,load,wrong=False):
    return "\n".join([".netlist","Vdrive input 0 AC 1",*body(model,load,wrong=wrong),".end",""])

def dc_deck(model,v,load):
    return ["Standard remote feedback TL072 test",f"Vdrive input 0 {v}",*body(model,load),".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_cgs304_remote_feedback_tl072","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl072):
    pinned(directory)
    previous=(ROOT/"database/source-revision-audits/cgs304-remote-feedback-651.json").read_bytes()
    if sha256(previous).hexdigest()!=PREVIOUS_SHA:raise ValueError("Prior rail budget receipt changed")
    model=translate_linear_poly(model_bytes(tl072,TL072_SHA));dc=[];ac=[]
    for v,l in itertools.product(VOLTAGES,LOADS):
        want=reference(v,l);result=run(dc_deck(model,v,l))["values"]
        err=float(max(abs(np.asarray(result)-want)))
        rail=abs(want[1])<12
        dc.append({"forced_input_V":v,"hypothetical_load_ohm":l,"actual_V":result,"independent_finite_gain_V":want,
                   "max_error_V":err,"prior_rail_guard":rail,"pass":err<=DC_LIMIT and rail})
    values=ac_responses({str(i):ac_deck(model,l)for i,l in enumerate(LOADS)},FREQS,probes=("amp","out"))
    for i,l in enumerate(LOADS):
        expected=np.asarray(reference(1.,l)[1:])
        for f,result in zip(FREQS,values[str(i)]):
            ratio=result/expected;db=float(max(abs(20*np.log10(abs(ratio)))));phase=float(max(abs(np.angle(ratio,deg=True))))
            ac.append({"hypothetical_load_ohm":l,"frequency_Hz":f,"actual_complex_V_per_V":[[z.real,z.imag]for z in result],
                       "error_db":db,"error_deg":phase,"pass":db<=DB_LIMIT and phase<=PHASE_LIMIT})
    wrong=ac_responses({"wrong":ac_deck(model,1000.,True)},(1000,),probes=("amp","out"))["wrong"][0]
    correct=values[str(LOADS.index(1000.))][FREQS.index(1000)]
    neg=float(max(abs(np.asarray(wrong)-correct)))
    if neg<.1:raise ValueError("Wrong feedback pickoff escaped")
    return {"scope":"generic_standard_remote_feedback_TL072_family_conditional_DC_AC",
            "model_sha256":TL072_SHA,"prior_rail_budget_receipt_sha256":PREVIOUS_SHA,
            "prior_rail_guard_refusals_preserved":2,"limits":{"DC_V":DC_LIMIT,"AC_db":DB_LIMIT,"AC_deg":PHASE_LIMIT},
            "dc_cases":len(dc),"dc_passes":sum(r["pass"]for r in dc),
            "ac_cases":len(ac),"ac_passes":sum(r["pass"]for r in ac),
            "dc_rows":dc,"ac_rows":ac,"wrong_feedback_before_series_delta_V_per_V":neg,
            "actual_TL072_grade_output_current_limit_and_stability_qualified":False,
            "manufacturer_drawing_redistributed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072:print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and manufacturer candidate model")
