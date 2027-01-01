"""Original visible precision rectifier forced branch states, not a diode model."""
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
import argparse

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="cf7f4bdd3bdb6253df40ae3e525525b2b0e92e7a582a522d91bb05ab87202aad"
GRAPH="addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
INPUTS=(-5.,-1.,-.01,0.,.01,1.,5.)
SOURCE_R=(0.,1000.)
LOADS=(10000.,100000.)
SIGNS=(-1,1)
PROBES=("minus","raw","rect","out")
A=1e6
LIMIT=3e-5


def expected(sign,v,rs,load,vf):
    if v==0:
        return None
    active=sign*v<0
    rect=-v*100000/(100000+rs) if active else 0.
    raw=rect+sign*vf if active else -sign*vf
    return [0.,raw,rect,rect*load/(1000+load)]


def deck(sign,v,rs,load,vf,*,mutant=False):
    if v==0:raise ValueError("Zero branch selection unsupported")
    active=sign*v<0
    lines=["Visible precision half-wave conditional branch",
           f"Vstim stim 0 {v:.17g}",segment("source","stim","input",rs),
           "Rin input minus 100k",f"Eamp raw 0 0 minus {A:.17g}",
           "Rfb "+("raw" if mutant else "rect")+" minus 100k",
           "Rseries rect out 1k",f"Rload out 0 {load:.17g}"]
    if active:
        lines.append(f"Vconduct raw rect {sign*vf:.17g}")
    else:
        lines.append(f"Vbypass raw minus {-sign*vf:.17g}")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc097_forced_rectifier","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    for name,digest in (("bmc097-intake-723.json",PRIOR),("len-mixer2-detector-evidence-261.json",GRAPH)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Exact source evidence differs")
    g=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())
    graph=[r for r in g["diode_family_typical_low_current_graph"]if round(r["current_a"]*1e6)in(10,50)]
    rows=[]
    for sign,v,rs,load,point in itertools.product(SIGNS,INPUTS,SOURCE_R,LOADS,graph):
        vf=point["typical_forward_v"]
        want=expected(sign,v,rs,load,vf)
        row={"desired_output_sign":sign,"input_v":v,"source_resistance_ohm":rs,
             "load_ohm":load,"imposed_voltage_from_typical_graph":point}
        if want is None:
            row.update(status="refused_zero_branch_ambiguity")
        else:
            actual=run(deck(sign,v,rs,load,vf))
            err=max(abs(a-b)for a,b in zip(actual,want))
            row.update(status="forced_active"if sign*v<0 else "forced_bypass",
                       actual=actual,expected=want,max_error_v=err,numeric_pass=err<=LIMIT)
        rows.append(row)
    vf=graph[0]["typical_forward_v"];mutants={}
    for sign in SIGNS:
        v=-sign
        a=run(deck(sign,v,1000.,10000.,vf,mutant=True))
        e=abs(a[-1]-expected(sign,v,1000.,10000.,vf)[-1])
        if e<=LIMIT:raise ValueError("Wrong pre-diode feedback escaped")
        mutants[str(sign)]=e
    tested=[r for r in rows if "numeric_pass"in r]
    return {"scope":"BMC097_visible_precision_rectifier_forced_active_and_bypass_branches",
            "prior_receipt_sha256":PRIOR,"graph_receipt_sha256":GRAPH,
            "hypothetical_gain":A,"voltage_limit_v":LIMIT,"rows":rows,
            "tested":len(tested),"passes":sum(r["numeric_pass"]for r in tested),
            "zero_branch_refused":sum(r["status"]=="refused_zero_branch_ambiguity"for r in rows),
            "pre_diode_feedback_mutant_errors_v":mutants,
            "actual_diode_current_voltage_and_switching_qualified":False,
            "physical_polarity_and_jacks_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
