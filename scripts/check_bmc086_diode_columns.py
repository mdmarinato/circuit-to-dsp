"""Four eight-diode columns at forced cutoff outputs from the conditioned DC receipt."""
import argparse
import bisect
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_detector_evidence import diode_graph,DIODE_SHA
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="20ddf3bbc35ea7ca0ec6b1ed5cff44f6fb23cf47c9c49c48ec55088f76327841"
GRAPH="addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
PROBES=tuple(f"n{c}{j}"for c in range(4)for j in range(1,8))+tuple(f"i(v{c}8)"for c in range(4))
V_LIMIT=1e-8
I_LIMIT=1e-11


def oracle(lower,upper,graph):
    drop=(upper-lower)/8
    vals=[g["typical_forward_v"]for g in graph]
    if drop<=0:return {"status":"refused_nonforward"}
    if drop<vals[0]:return {"status":"refused_below_graph"}
    if drop>vals[-1]:return {"status":"refused_above_graph"}
    j=min(bisect.bisect_right(vals,drop)-1,len(vals)-2)
    l,h=graph[j:j+2]
    resistance=(h["typical_forward_v"]-l["typical_forward_v"])/(h["current_a"]-l["current_a"])
    offset=l["typical_forward_v"]-resistance*l["current_a"]
    cur=(drop-offset)/resistance
    return {"status":"supported","segment":j,"each_forward_v":drop,"each_column_current_a":cur,
            "segment_resistance_ohm":resistance,"offset_v":offset,
            "expected":[upper-i*drop for i in range(1,8)]*4+[cur]*4}


def deck(lower,upper,a,*,mutant=False):
    lines=["Four BMC086 forward-only columns",f"Vtop top 0 {upper:.17g}",f"Vbottom bottom 0 {lower:.17g}"]
    for c in range(4):
        for j in range(1,9):
            p="top"if j==1 else f"n{c}{j-1}"
            n="bottom"if j==8 else f"n{c}{j}"
            if mutant and c==3 and j==4:
                lines.append(f"Vshort {p} {n} 0")
            else:
                mid=f"d{c}{j}"
                lines.extend([f"R{c}{j} {p} {mid} {a['segment_resistance_ohm']:.17g}",
                              f"V{c}{j} {mid} {n} {a['offset_v']:.17g}"])
        lines.extend([f"Vprevious{c} prior{c} 0 0",f"Ccross{c} prior{c} n{c}4 .047u"])
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc086_diode_columns","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure(diode):
    src=(ROOT/"database/source-revision-audits/bmc086-cutoff-control-774.json").read_bytes()
    if sha256(src).hexdigest()!=PRIOR:raise ValueError("Prior cutoff receipt differs")
    exact=(ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(exact).hexdigest()!=GRAPH:raise ValueError("Prior graph source differs")
    graph=diode_graph(diode)
    if graph!=json.loads(exact)["diode_family_typical_low_current_graph"]:raise ValueError("Graph differs")
    rows=[]
    for original in json.loads(src)["rows"]:
        lower,upper=original["actual"][-2:]
        a=oracle(lower,upper,graph)
        row={"rail_v":original["rail_v"],"freq_wiper_resistor_ohm":original["freq_wiper_resistor_ohm"],
             "fractions":original["electrical_fractions"],"visible_cv_v":original["visible_cv_v"],
             "forced_lower_v":lower,"forced_upper_v":upper,**a}
        if a["status"]=="supported":
            values=run(deck(lower,upper,a));want=a["expected"]
            ve=max(abs(x-y)for x,y in zip(values[:28],want[:28]));ie=max(abs(x-y)for x,y in zip(values[28:],want[28:]))
            j=a["segment"];g1,g2=graph[j:j+2]
            inside=all(g1["current_a"]-I_LIMIT<=x<=g2["current_a"]+I_LIMIT for x in values[28:])
            row.update(actual=values,max_voltage_error_v=ve,max_current_error_a=ie,within_segment=inside,
                       pass_all=inside and ve<=V_LIMIT and ie<=I_LIMIT)
        rows.append(row)
    tested=[r for r in rows if "pass_all"in r]
    sample=tested[len(tested)//2];mutant=run(deck(sample["forced_lower_v"],sample["forced_upper_v"],sample,mutant=True))
    error=abs(mutant[24]-sample["expected"][24])
    if error<=V_LIMIT:raise ValueError("Bypassing one diode escaped")
    return {"scope":"BMC086_four_eight_diode_columns_forced_control_boundaries_bounded_25C_family_typical_graph",
            "prior_cutoff_sha256":PRIOR,"graph_receipt_sha256":GRAPH,"manufacturer_pdf_sha256":DIODE_SHA,
            "voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,"rows":rows,"tested":len(tested),
            "passes":sum(r["pass_all"]for r in tested),"refused_nonforward":sum(r["status"]=="refused_nonforward"for r in rows),
            "refused_below_graph":sum(r["status"]=="refused_below_graph"for r in rows),
            "refused_above_graph":sum(r["status"]=="refused_above_graph"for r in rows),
            "missing_diode_mutant_error_v":error,
            "actual_cutoff_amplifier_loading_and_fitted_diode_qualified":False,
            "reverse_leakage_and_actual_buffer_input_current_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");p.add_argument("--diode",type=Path)
    a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.diode:print(json.dumps(measure(a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("--diode required")
