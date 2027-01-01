"""PHRSR output boundary using pinned translated TL072 family, not actual DAC/LED model."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_dac_output import PATHS,LOADS,FREQS,PROBES,reference
from scripts.check_super_phrsr_intake import pinned
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as worker
from scripts.spice_decks import ac_responses

DC_LIMIT=.01
DB_LIMIT=.1
PHASE_LIMIT=2.
PRIOR_SHA="7ab8320e431a49830eaf207115139dcc5250c57cf3a0360edc2256761854c957"

def body(model,path,load,*,wrong=False):
    rows=["Rground minus 0 100k","Rfeedback amp minus 100k",
          "Vplus vp 0 12","Vminus vn 0 -12","Xamp drive minus vp vn amp TL072",
          "Rseries amp out 1k",f"Rload out 0 {load:.17g}"]
    if path!="CLK"and not wrong:rows+=["Cfeedback amp minus 1n"]
    return [*rows,*model.strip().splitlines()]

def ac_deck(model,path,load,wrong=False):
    return "\n".join([".netlist","Vdac drive 0 AC 1",*body(model,path,load,wrong=wrong),".end",""])

def dc_deck(model,path,load,voltage):
    return ["PHRSR candidate TL072 output DC",f"Vdac drive 0 {voltage:.17g}",*body(model,path,load),".op",".end"]

def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_super_phrsr_dac_output_tl072","--worker"],
        input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)

def measure(directory,tl072):
    pinned(directory)
    prior=(ROOT/"database/source-revision-audits/super-phrsr-dac-output-642.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Exact earlier strict reference receipt differs")
    model=translate_linear_poly(model_bytes(tl072,TL072_SHA))
    dc=[];ac=[]
    for path,load,v in itertools.product(PATHS,LOADS,(0.,1.65,3.3)):
        expected=[2*v,2*v*load/(load+1000)]
        actual=run(dc_deck(model,path,load,v))["values"]
        err=float(max(abs(np.asarray(actual)-expected)))
        dc.append({"visible_path":path,"hypothetical_output_load_ohm":load,"forced_DAC_V":v,
                   "actual_V":actual,"ideal_V":expected,"max_error_V":err,"pass":err<=DC_LIMIT})
    conditions=list(itertools.product(PATHS,LOADS))
    data=ac_responses({str(i):ac_deck(model,path,load)for i,(path,load)in enumerate(conditions)},FREQS,probes=PROBES)
    for i,(path,load)in enumerate(conditions):
        for f,z in zip(FREQS,data[str(i)]):
            expected=reference(path,load,f)
            ratio=np.asarray(z)/expected
            db=float(max(abs(20*np.log10(abs(ratio)))));phase=float(max(abs(np.angle(ratio,deg=True))))
            ac.append({"visible_path":path,"hypothetical_output_load_ohm":load,"frequency_Hz":f,
                       "actual_complex_V_per_V":[[x.real,x.imag]for x in z],"error_db":db,"error_deg":phase,
                       "pass":db<=DB_LIMIT and phase<=PHASE_LIMIT})
    wrong=ac_responses({"wrong":ac_deck(model,"AOUT",10000.,True)},(10000,),probes=PROBES)["wrong"][0]
    orig=data[str(conditions.index(("AOUT",10000.)))][FREQS.index(10000)]
    neg=float(max(abs(np.asarray(wrong)-orig)))
    if neg<.1:raise ValueError("Missing feedback capacitor escaped candidate-model control")
    return {"scope":"PHRSR_original_output_stages_forced_DAC_with_translated_TL072_family",
            "manufacturer_model_sha256":TL072_SHA,"strict_ideal_receipt_sha256":PRIOR_SHA,
            "prior_ideal_numerical_refusals_preserved":24,"limits":{"DC_V":DC_LIMIT,"AC_db":DB_LIMIT,"AC_deg":PHASE_LIMIT},
            "dc_cases":len(dc),"dc_passes":sum(r["pass"]for r in dc),
            "ac_cases":len(ac),"ac_passes":sum(r["pass"]for r in ac),
            "dc_rows":dc,"ac_rows":ac,"missing_feedback_cap_delta_V_per_V":neg,
            "actual_TL072D_grade_DAC_and_LED_load_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072:print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and TL072 model")
