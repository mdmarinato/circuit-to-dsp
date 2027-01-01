"""Necessary current-budget boundary with the original 10k feed and 1k emitter link."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="33512c723258ce77353ff01a90354451936348d45a1e8dbf11e857b11328d313"
GRAPH="addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
BASES=(.5,.65,.8)
COLLECTORS=(.1,.5,1.)
DELTAS=(-.1,0.,.001,.002,.02,.1,.2,.3)
PROBES=("i(vrail)","i(vemit)")
LIMIT=1e-11


def expected(base,delta):
    return [-(12-base)/10000,-delta/1000]


def deck(base,collector,delta,*,mutant=False):
    return ["BMC080 forced current budget","Vrail vp 0 12",f"Vbase base 0 {base:.17g}",
            f"Vcollector collector 0 {collector:.17g}",f"Vemit emit 0 {collector+delta:.17g}",
            "Rfeed vp base 10k","Remit emit collector "+("10k"if mutant else"1k"),".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc080_current_boundary","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    for name,digest in (("bmc080-visible-connectivity-763.json",PRIOR),("len-mixer2-detector-evidence-261.json",GRAPH)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:raise ValueError("Exact source review differs")
    graph=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_text())["diode_family_typical_low_current_graph"]
    # Merely a necessary bound for two forward diode-column currents IF
    # their sum equals this imposed tail current. Actual base currents cause
    # differences; the real transistor current split has not been established.
    grid=[r["current_a"]for r in graph]
    bounds=[2*grid[0],2*grid[-1]]
    rows=[]
    for base,collector,delta in itertools.product(BASES,COLLECTORS,DELTAS):
        a=run(deck(base,collector,delta));want=expected(base,delta)
        e=max(abs(x-y)for x,y in zip(a,want));tail=-a[1]
        possible=bounds[0]-LIMIT<=tail<=bounds[1]+LIMIT
        rows.append({"imposed_sink_base_v":base,"imposed_collector_v":collector,"imposed_emitter_minus_collector_v":delta,
                     "actual_source_current_a":a,"expected_source_current_a":want,"max_error_a":e,
                     "necessary_two_column_graph_sum_possible_if_equal_tail":possible,"pass":e<=LIMIT})
    mutant=run(deck(.65,.5,.1,mutant=True))
    error=abs(mutant[1]-expected(.65,.1)[1])
    if error<=LIMIT:raise ValueError("Wrong emitter series resistor escaped")
    return {"scope":"BMC080_original_current_control_passive_budget_under_forced_nodes",
            "visible_review_sha256":PRIOR,"graph_receipt_sha256":GRAPH,"limit_a":LIMIT,
            "if_tail_equals_two_forward_column_sum_necessary_bounds_a":bounds,
            "rows":rows,"passes":sum(r["pass"]for r in rows),
            "inside_necessary_sum":sum(r["necessary_two_column_graph_sum_possible_if_equal_tail"]for r in rows),
            "outside_necessary_sum":sum(not r["necessary_two_column_graph_sum_possible_if_equal_tail"]for r in rows),
            "wrong_emitter_series_error_a":error,"actual_transistor_base_currents_and_split_qualified":False,
            "actual_tail_equals_sum_not_established":True,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
