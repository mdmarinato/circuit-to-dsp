"""Conditional forced-state current budget, not a 12 V CD4066 model."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="6483c48db7b4a675b2106752e6352b958c21a31177aaab6b061ff11aac513a6f"
# Independent hypothetical constant resistances from supplier table
# test values at 10/15 V; no inferred guarantee at the source's 12 V.
RON=(125.,180.,240.,400.)
VOLTAGES=(0.,1.,5.,10.,12.)
SMOOTH=(0.,50000.,250000.,500000.)
PROBES=("held","other","i(vheld)")
CURRENT_LIMIT=.01
NUMERIC_LIMIT=1e-10


def reference(role,ron,v,other,smooth=0.):
    if not(0<=v<=12 and 0<=other<=12):
        raise ValueError("Outside documented candidate signal rails")
    if role=="reset":resistance=ron
    elif role=="discharge":resistance=10000+2*ron
    elif role=="transfer":resistance=ron+smooth
    else:raise ValueError("Unknown conditional role")
    return [v,other,-(v-other)/resistance]


def deck(role,ron,v,other,smooth=0.,*,mutant=False):
    lines=["BMC075 forced capacitor-node current budget",f"Vheld held 0 {v:.17g}",f"Vother other 0 {other:.17g}"]
    if role=="reset":lines += [f"Rreset held other {ron:.17g}"]
    elif role=="discharge":
        lines += ["Rlim held mid "+("1"if mutant else"10k"),f"Rfirst mid second {ron:.17g}",f"Rsecond second other {ron:.17g}"]
    elif role=="transfer":
        lines += [f"Rtransfer held mid {ron:.17g}",segment("smooth","mid","other",smooth)]
    else:raise ValueError("Unknown role")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc075_switch_current_budget","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc075-cd4066-reference-739.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact candidate documentary limits differ")
    conditions=[(role,ron,v,0.,0.)for role,ron,v in itertools.product(("reset","discharge"),RON,VOLTAGES)]
    conditions += [("transfer",ron,v,other,smooth)for ron,(v,other),smooth in itertools.product(
                   RON,((0.,12.),(12.,0.),(10.,5.),(5.,10.),(5.,5.)),SMOOTH)]
    rows=[]
    for role,ron,v,other,smooth in conditions:
        expected=reference(role,ron,v,other,smooth);observed=run(deck(role,ron,v,other,smooth))
        error=max(abs(a-b)for a,b in zip(observed,expected))
        rows.append({"role":role,"hypothetical_ron_ohm":ron,"forced_held_v":v,"forced_other_v":other,
                     "hypothetical_smooth_ohm":smooth,"expected":expected,"actual":observed,
                     "max_error":error,"numeric_pass":error<=NUMERIC_LIMIT,
                     "within_candidate_continuous_current_reference":abs(expected[-1])<=CURRENT_LIMIT})
    mutant=run(deck("discharge",125.,10.,0.,mutant=True))
    error=abs(mutant[-1]-reference("discharge",125.,10.,0.)[-1])
    if error<=NUMERIC_LIMIT:raise ValueError("Discharge resistor mutation escaped")
    return {"scope":"BMC075_forced_capacitor_voltage_switch_current_budget",
            "prior_receipt_sha256":PRIOR,"hypothetical_ron_values_ohm":RON,
            "candidate_continuous_current_reference_a":CURRENT_LIMIT,"numeric_limit":NUMERIC_LIMIT,
            "rows":rows,"numeric_passes":sum(r["numeric_pass"]for r in rows),
            "within_continuous_reference":sum(r["within_candidate_continuous_current_reference"]for r in rows),
            "wrong_discharge_resistor_error_a":error,"actual_12v_ron_qualified":False,
            "continuous_limit_is_not_pulse_rating":True,"actual_pulse_current_safety_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
