"""Bounded family-typical forward DC graph with both seven-diode columns.

The collector currents are externally imposed. No actual BJT bias or
full nonlinear filter is established; unsupported domain produces no output.
"""
import argparse
import bisect
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_detector_evidence import diode_graph,DIODE_SHA
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="33512c723258ce77353ff01a90354451936348d45a1e8dbf11e857b11328d313"
GRAPH="addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
CURRENTS=(-1e-6,0.,.5e-6,1.5e-6,4e-6,8e-6,15e-6,40e-6,75e-6,200e-6)
PROBES=tuple(f"{side}{j}"for side in ("l","r")for j in range(1,8))+("i(vl7)","i(vr7)")
V_LIMIT=1e-8
I_LIMIT=1e-11


def segment(current,graph):
    grid=[g["current_a"]for g in graph]
    if current<=0:return {"status":"refused_nonforward"}
    if current<grid[0]:return {"status":"refused_below_graph"}
    if current>grid[-1]:return {"status":"refused_above_graph"}
    index=min(bisect.bisect_right(grid,current)-1,len(grid)-2)
    a,b=graph[index:index+2]
    slope=(b["typical_forward_v"]-a["typical_forward_v"])/(b["current_a"]-a["current_a"])
    offset=a["typical_forward_v"]-slope*a["current_a"]
    vf=offset+slope*current
    return {"status":"conditional_graph_segment","segment":index,"slope_ohm":slope,"offset_v":offset,
            "forward_v":vf,"expected_nodes_v":[12-j*vf for j in range(1,8)]}


def deck(currents,segments,*,mutant=False):
    lines=["BMC080 forced forward-only two columns","Vrail rail 0 12"]
    for side,cur,seg in zip(("l","r"),currents,segments):
        for j in range(1,8):
            a="rail"if j==1 else f"{side}{j-1}";b=f"{side}{j}";inter=f"{side}d{j}"
            # Mutation bypasses one physical diode while preserving node names.
            if mutant and side=="r" and j==4:
                lines.append(f"Vshort {a} {b} 0")
            else:
                lines.extend([f"R{side}{j} {a} {inter} {seg['slope_ohm']:.17g}",
                              f"V{side}{j} {inter} {b} {seg['offset_v']:.17g}"])
        lines.append(f"I{side} {side}7 0 {cur:.17g}")
    for j in range(3,7):
        lines.append(f"Ccross{j} l{j} r{j} .1u")
    return lines+[".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc080_diode_columns","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure(diode):
    for name,digest in (("bmc080-visible-connectivity-763.json",PRIOR),("len-mixer2-detector-evidence-261.json",GRAPH)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:raise ValueError("Original review differs")
    graph=diode_graph(diode)
    if graph!=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_text())["diode_family_typical_low_current_graph"]:
        raise ValueError("Original forward graph differs")
    rows=[]
    for currents in itertools.product(CURRENTS,repeat=2):
        ss=[segment(c,graph)for c in currents]
        row={"forced_column_currents_a":currents,"domains":[s["status"]for s in ss]}
        if not all(s["status"]=="conditional_graph_segment"for s in ss):
            row["status"]="refused_at_least_one_column"
        else:
            expected=ss[0]["expected_nodes_v"]+ss[1]["expected_nodes_v"]+list(currents)
            actual=run(deck(currents,ss))
            ve=max(abs(a-b)for a,b in zip(actual[:14],expected[:14]))
            ie=max(abs(a-b)for a,b in zip(actual[14:],expected[14:]))
            row.update(status="conditional_graph",segments=[s["segment"]for s in ss],expected=expected,actual=actual,
                       max_voltage_error_v=ve,max_current_error_a=ie,pass_all=ve<=V_LIMIT and ie<=I_LIMIT)
        rows.append(row)
    cc=(15e-6,40e-6);ss=[segment(c,graph)for c in cc]
    mutant=run(deck(cc,ss,mutant=True));err=abs(mutant[13]-ss[1]["expected_nodes_v"][-1])
    if err<=V_LIMIT:raise ValueError("Bypassed diode escaped")
    tested=[r for r in rows if "pass_all"in r]
    return {"scope":"BMC080_two_seven_diode_columns_forced_current_bounded_family_typical_graph_at_25C",
            "visible_review_sha256":PRIOR,"graph_receipt_sha256":GRAPH,"manufacturer_pdf_sha256":DIODE_SHA,
            "rows":rows,"tested":len(tested),"passes":sum(r["pass_all"]for r in tested),
            "domain_refused":len(rows)-len(tested),"voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,
            "bypassed_diode_mutant_error_v":err,"actual_fitted_diode_and_current_control_qualified":False,
            "reverse_leakage_and_recovery_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");p.add_argument("--diode",type=Path)
    a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.diode:print(json.dumps(measure(a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("--diode required")
